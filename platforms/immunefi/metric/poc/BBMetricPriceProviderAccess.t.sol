// SPDX-License-Identifier: MIT
pragma solidity ^0.8.35;

import {MetricOmmPoolPriceProviderTest} from "./MetricOmmPool.priceProvider.t.sol";
import {PoolParameters} from "../contracts/types/FactoryOperation.sol";
import {PoolStateLibrary} from "../contracts/libraries/PoolStateLibrary.sol";
import {
  IMetricOmmPoolFactoryPoolAdmin
} from "../contracts/interfaces/IMetricOmmPoolFactory/IMetricOmmPoolFactoryPoolAdmin.sol";
import {MockOracle} from "./mocks/MockOracle.sol";

contract BBMetricPriceProviderAccess is MetricOmmPoolPriceProviderTest {
  function test_unrelatedWalletCannotProposeOrExecutePriceProviderChange() public {
    PoolParameters memory params = _defaultParams();
    params.priceProviderTimelock = PRICE_PROVIDER_TIMELOCK;
    params.salt = keccak256("bb_price_provider_access");
    address pool = factory.createPool(params);
    address unrelated = makeAddr("unrelated");

    MockOracle replacement = new MockOracle();
    replacement.setTokens(params.token0, params.token1);
    replacement.setBidAndAskPrice(uint128(2 ** 64), uint128(2 ** 64 + 1));

    address original = PoolStateLibrary._slot3(pool);
    assertEq(original, address(oracle));

    vm.prank(unrelated);
    vm.expectRevert(IMetricOmmPoolFactoryPoolAdmin.NotPoolAdmin.selector);
    factory.proposePoolPriceProvider(pool, address(replacement));
    assertEq(factory.pendingPriceProvider(pool), address(0));
    assertEq(PoolStateLibrary._slot3(pool), original);

    vm.prank(admin);
    factory.proposePoolPriceProvider(pool, address(replacement));
    uint256 executeAfter = factory.pendingPriceProviderExecuteAfter(pool);
    assertEq(factory.pendingPriceProvider(pool), address(replacement));

    vm.prank(unrelated);
    vm.expectRevert(IMetricOmmPoolFactoryPoolAdmin.NotPoolAdmin.selector);
    factory.executePoolPriceProviderUpdate(pool);
    assertEq(PoolStateLibrary._slot3(pool), original);

    vm.prank(admin);
    vm.expectRevert(
      abi.encodeWithSelector(
        IMetricOmmPoolFactoryPoolAdmin.PriceProviderTimelockNotElapsed.selector, executeAfter, block.timestamp
      )
    );
    factory.executePoolPriceProviderUpdate(pool);
    assertEq(PoolStateLibrary._slot3(pool), original);
    assertEq(factory.pendingPriceProvider(pool), address(replacement));

    vm.warp(executeAfter);
    vm.prank(unrelated);
    vm.expectRevert(IMetricOmmPoolFactoryPoolAdmin.NotPoolAdmin.selector);
    factory.executePoolPriceProviderUpdate(pool);
    assertEq(PoolStateLibrary._slot3(pool), original);

    vm.prank(admin);
    factory.executePoolPriceProviderUpdate(pool);
    assertEq(PoolStateLibrary._slot3(pool), address(replacement));
    assertEq(factory.pendingPriceProvider(pool), address(0));
    assertEq(factory.pendingPriceProviderExecuteAfter(pool), 0);
  }
}
