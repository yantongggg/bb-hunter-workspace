import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import http from 'node:http';
import { deserialize, serialize } from 'flags/next';

const secret = crypto.randomBytes(32).toString('base64url');
const wrongSecret = crypto.randomBytes(32).toString('base64url');

// These model two independently precomputed routes in one application. The
// application-wide FLAGS_SECRET is shared, as documented by the SDK.
const publicGroup = [
  {
    key: 'public-banner',
    options: [{ value: 'off' }, { value: 'on' }],
  },
];
const previewGroup = [
  {
    key: 'release-channel',
    options: [{ value: 'stable' }, { value: 'internal-preview' }],
  },
];

const publicCode = await serialize(publicGroup, ['on'], secret);
const legitimatePreviewCode = await serialize(previewGroup, ['stable'], secret);

const decode = (group, code, key) =>
  deserialize(group, code, secret).then((values) => values[key]);

const server = http.createServer(async (request, response) => {
  try {
    const url = new URL(request.url, 'http://127.0.0.1');
    const [, route, code] = url.pathname.split('/');

    if (route === 'public') {
      const value = await decode(publicGroup, code, 'public-banner');
      response.end(`public:${value}`);
      return;
    }

    if (route === 'preview') {
      const value = await decode(previewGroup, code, 'release-channel');
      response.end(
        value === 'internal-preview'
          ? 'PREVIEW_CANARY_20261029'
          : 'stable-release',
      );
      return;
    }

    response.writeHead(404).end('not found');
  } catch {
    response.writeHead(401).end('invalid code');
  }
});

await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
const address = server.address();
assert(address && typeof address === 'object');
const baseUrl = `http://127.0.0.1:${address.port}`;

try {
  const publicResponse = await fetch(`${baseUrl}/public/${publicCode}`);
  const publicBody = await publicResponse.text();

  const baselineResponse = await fetch(
    `${baseUrl}/preview/${legitimatePreviewCode}`,
  );
  const baselineBody = await baselineResponse.text();

  // Attack: copy a genuine code from the public route into the second route.
  const replayResponse = await fetch(`${baseUrl}/preview/${publicCode}`);
  const replayBody = await replayResponse.text();

  let wrongSecretRejected = false;
  try {
    await deserialize(previewGroup, publicCode, wrongSecret);
  } catch {
    wrongSecretRejected = true;
  }

  const tamperedCode = `${publicCode.slice(0, -1)}${
    publicCode.endsWith('A') ? 'B' : 'A'
  }`;
  const tamperedResponse = await fetch(`${baseUrl}/preview/${tamperedCode}`);
  const tamperedBody = await tamperedResponse.text();

  const result = {
    package: 'flags@4.4.0',
    publicCodeAcceptedByPublicGroup: publicBody === 'public:on',
    legitimatePreviewBaseline: baselineBody,
    replayedPublicCodeAcceptedByDifferentGroup: replayResponse.status === 200,
    replayedPublicCodeRecoveredPreviewCanary:
      replayBody === 'PREVIEW_CANARY_20261029',
    wrongSecretRejected,
    tamperedCodeRejected:
      tamperedResponse.status === 401 && tamperedBody === 'invalid code',
  };

  assert.equal(result.publicCodeAcceptedByPublicGroup, true);
  assert.equal(result.legitimatePreviewBaseline, 'stable-release');
  assert.equal(result.replayedPublicCodeAcceptedByDifferentGroup, true);
  assert.equal(result.replayedPublicCodeRecoveredPreviewCanary, true);
  assert.equal(result.wrongSecretRejected, true);
  assert.equal(result.tamperedCodeRejected, true);

  console.log(JSON.stringify(result, null, 2));
} finally {
  await new Promise((resolve, reject) =>
    server.close((error) => (error ? reject(error) : resolve())),
  );
}
