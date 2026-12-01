// SPDX-License-Identifier: MIT
pragma solidity ^0.8.35;

import {SimpleRouterTestBase} from "./helpers/SimpleRouterTestBase.sol";
import {IMetricOmmSimpleRouter} from "../contracts/interfaces/IMetricOmmSimpleRouter.sol";

contract BBMetricRouterCallback is SimpleRouterTestBase {
  function _route(address firstToken) internal view returns (IMetricOmmSimpleRouter.ExactOutputParams memory p) {
    address[] memory tokens = new address[](3);
    tokens[0] = firstToken;
    tokens[1] = address(token1);
    tokens[2] = address(token2);
    address[] memory pools = new address[](2);
    pools[0] = address(pool);
    pools[1] = address(pool12);
    p = IMetricOmmSimpleRouter.ExactOutputParams({
      tokens: tokens,
      pools: pools,
      extensionDatas: new bytes[](2),
      zeroForOneBitMap: 3,
      amountOut: 1_000,
      amountInMaximum: 10_000,
      recipient: recipient,
      deadline: _deadline()
    });
  }

  function test_wrongFirstTokenCannotSettleExactOutputRoute() public {
    uint256 wethBefore = weth.balanceOf(swapper);
    uint256 token2Before = token2.balanceOf(recipient);
    vm.prank(swapper);
    uint256 spent = router.exactOutput(_route(address(weth)));
    assertEq(wethBefore - weth.balanceOf(swapper), spent);
    assertEq(token2.balanceOf(recipient) - token2Before, 1_000);

    uint256 wethAfter = weth.balanceOf(swapper);
    uint256 token2After = token2.balanceOf(recipient);
    vm.prank(swapper);
    vm.expectRevert();
    router.exactOutput(_route(address(token2)));
    assertEq(weth.balanceOf(swapper), wethAfter);
    assertEq(token2.balanceOf(recipient), token2After);
  }
}
