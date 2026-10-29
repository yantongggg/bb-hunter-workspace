package api4

import (
	"context"
	"encoding/json"
	"testing"
	"time"

	"github.com/stretchr/testify/require"

	"github.com/mattermost/mattermost/server/public/model"
)

// TestBBGuestReceivesInvisibleUsersPublicCPAValue is an isolated regression
// test for a researcher-owned Mattermost checkout. It creates only synthetic
// users and values. Do not run it against a hosted deployment.
func TestBBGuestReceivesInvisibleUsersPublicCPAValue(t *testing.T) {
	th := Setup(t).InitBasic(t)
	th.App.Srv().SetLicense(model.NewTestLicenseSKU(model.LicenseShortSkuEnterprise))
	th.App.UpdateConfig(func(cfg *model.Config) { *cfg.GuestAccountsSettings.Enable = true })

	password := model.NewTestPassword()
	guest, appErr := th.App.CreateGuest(th.Context, &model.User{
		Email:         th.GenerateTestEmail(),
		Username:      GenerateTestUsername(),
		Password:      password,
		EmailVerified: true,
	})
	require.Nil(t, appErr)
	guestClient := th.CreateClient()
	_, _, err := guestClient.Login(context.Background(), guest.Username, password)
	require.NoError(t, err)

	canSee, appErr := th.App.UserCanSeeOtherUser(th.Context, guest.Id, th.BasicUser.Id)
	require.Nil(t, appErr)
	require.False(t, canSee, "negative control: guest must not be allowed to see target user")

	field, resp, err := th.SystemAdminClient.CreateCPAField(context.Background(), &model.PropertyField{
		Name: "bb_public_marker_" + model.NewId(),
		Type: model.PropertyFieldTypeText,
	})
	require.NoError(t, err)
	require.Equal(t, 201, resp.StatusCode)

	_, resp, err = guestClient.ListCPAValues(context.Background(), th.BasicUser.Id)
	require.Error(t, err)
	require.Equal(t, 403, resp.StatusCode, "negative control: direct HTTP read must be forbidden")

	guestWS := th.CreateConnectedWebSocketClientWithClient(t, guestClient)
	defer guestWS.Close()

	marker := "BB-SYNTHETIC-CPA-SECRET-" + model.NewId()
	_, resp, err = th.Client.PatchCPAValues(context.Background(), map[string]json.RawMessage{
		field.ID: json.RawMessage(`"` + marker + `"`),
	})
	require.NoError(t, err)
	require.Equal(t, 200, resp.StatusCode)

	var observed string
	require.Eventually(t, func() bool {
		select {
		case event := <-guestWS.EventChannel:
			if event.EventType() != model.WebsocketEventCPAValuesUpdated {
				return false
			}
			raw, marshalErr := json.Marshal(event.GetData()["values"])
			if marshalErr != nil {
				return false
			}
			var values map[string]json.RawMessage
			if json.Unmarshal(raw, &values) != nil {
				return false
			}
			if json.Unmarshal(values[field.ID], &observed) != nil {
				return false
			}
			return observed == marker
		default:
			return false
		}
	}, 5*time.Second, 50*time.Millisecond)

	require.Equal(t, marker, observed)
	t.Log("control_http_status=403 websocket_exact_marker=true")
}
