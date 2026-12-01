// SPDX-License-Identifier: MIT
pragma solidity ^0.8.35;

import {MetricOmmPoolBaseTest} from "./MetricOmmPool.base.t.sol";
import {BinState} from "../contracts/types/PoolStorage.sol";
import {CompressedOracleV1} from "metric-oracle/contracts/oracles/compressed/CompressedOracle.sol";
import {AnchoredPriceProvider} from "metric-oracle/contracts/AnchoredPriceProvider.sol";
import {IAnchoredProviderFactory} from "metric-oracle/contracts/interfaces/IAnchoredProviderFactory.sol";

contract BBMetricRealOracleIntegration is MetricOmmPoolBaseTest {
  CompressedOracleV1 internal realOracle;
  AnchoredPriceProvider internal realProvider;
  bytes32 internal feed;
  address internal creator = address(0xC0FFEE);
  address internal attacker = address(0xBAD);

  function setUp() public override {
    super.setUp();
    vm.warp(1_700_000_000);
    realOracle = new CompressedOracleV1(address(this), 0);
    feed = realOracle.feedIdOf(creator, 1, 0);
    realProvider = new AnchoredPriceProvider(
      address(this), address(realOracle), feed, bytes32(0), 1e14, 1 hours, 1e18,
      false, 0, address(token0), address(token1),
      IAnchoredProviderFactory.InitialConfig({
        source: address(0), baseMaxStaleness: 1 hours, quoteMaxStaleness: 1 hours,
        baseSpreadMult: 1e18, quoteSpreadMult: 1e18
      })
    );
    (BinState[] memory nn, BinState[] memory ng) = _defaultBinStateArrays();
    pool = _deployPoolAndRegister(PoolDeployParams({
      priceProvider: address(realProvider), extensions: _emptyExtensions(),
      extensionOrders: _emptyExtensionOrders(), immutablePriceProvider: true,
      protocolSpreadFeeE6: PROTOCOL_FEE, adminSpreadFeeE6: ADMIN_FEE,
      curBinDistFromProvidedPriceE6: 0, nonNegativeBinStates: nn, negativeBinStates: ng,
      protocolNotionalFeeE8: 0, adminNotionalFeeE8: 0,
      immutablePriceProviderForRegistry: address(realProvider), lowestBin: -1, highestBin: 0
    }));
    _approveUsersForPool(address(pool));
    _addLiquidity(1, -5, 4, 10_000_000, 0);
    _push(creator, 125_000_000); // 125m << 3 = 1e9 at 8 decimals, price 10.
  }

  function _push(address sender, uint32 mantissa) internal {
    _pushTo(sender, mantissa, 1);
  }

  function _pushTo(address sender, uint32 mantissa, uint8 slotId) internal {
    uint32 packed = uint32((3 << 27) | mantissa);
    uint48 raw = (uint48(packed) << 16) | (uint48(3) << 8) | 5;
    uint256 word = (uint256(raw) << 208) | (uint256(block.timestamp * 1000) << 8) | slotId;
    vm.prank(sender);
    (bool ok,) = address(realOracle).call(abi.encodePacked(bytes1(0), bytes32(word)));
    assertTrue(ok);
  }

  function test_attackerNamespaceCannotChangePoolPriceOrFunds() public {
    (uint128 bidBefore, uint128 askBefore) = pool.getSellAndBuyPrices();
    uint256 outBefore = token0.balanceOf(users[0]);
    uint256 inBefore = token1.balanceOf(_getCallerAddress(0));
    _push(attacker, 62_500_000); // attacker writes a different price to its own namespace.
    (uint128 bidAfter, uint128 askAfter) = pool.getSellAndBuyPrices();
    assertEq(bidAfter, bidBefore);
    assertEq(askAfter, askBefore);
    (int256 a0, int256 a1) = _swap(0, users[0], false, _i128ExactIn(100_000), type(uint128).max);
    assertEq(token0.balanceOf(users[0]) - outBefore, uint256(-a0));
    assertEq(inBefore - token1.balanceOf(_getCallerAddress(0)), uint256(a1));
  }

  function test_actualOracleStaleFeedCannotMoveFunds() public {
    uint256 outBefore = token0.balanceOf(users[0]);
    uint256 inBefore = token1.balanceOf(_getCallerAddress(0));
    vm.warp(block.timestamp + 1 hours + 1);
    vm.expectRevert();
    _swap(0, users[0], false, _i128ExactIn(100_000), type(uint128).max);
    assertEq(token0.balanceOf(users[0]), outBefore);
    assertEq(token1.balanceOf(_getCallerAddress(0)), inBefore);
  }

  function test_syntheticQuoteLegExpiryHaltsPoolSwap() public {
    bytes32 quoteFeed = realOracle.feedIdOf(creator, 2, 0);
    _pushTo(creator, 25_000_000, 2); // quote price 2, base price 10.
    realProvider = new AnchoredPriceProvider(
      address(this), address(realOracle), feed, quoteFeed, 1e14, 1 hours, 1e18,
      false, 0, address(token0), address(token1),
      IAnchoredProviderFactory.InitialConfig({
        source: address(0), baseMaxStaleness: 1 hours, quoteMaxStaleness: 1 hours,
        baseSpreadMult: 1e18, quoteSpreadMult: 1e18
      })
    );
    (BinState[] memory nn, BinState[] memory ng) = _defaultBinStateArrays();
    pool = _deployPoolAndRegister(PoolDeployParams({
      priceProvider: address(realProvider), extensions: _emptyExtensions(),
      extensionOrders: _emptyExtensionOrders(), immutablePriceProvider: true,
      protocolSpreadFeeE6: PROTOCOL_FEE, adminSpreadFeeE6: ADMIN_FEE,
      curBinDistFromProvidedPriceE6: 0, nonNegativeBinStates: nn, negativeBinStates: ng,
      protocolNotionalFeeE8: 0, adminNotionalFeeE8: 0,
      immutablePriceProviderForRegistry: address(realProvider), lowestBin: -1, highestBin: 0
    }));
    _approveUsersForPool(address(pool));
    _addLiquidity(1, -5, 4, 10_000_000, 0);

    (int256 a0, int256 a1) = _swap(0, users[0], false, _i128ExactIn(100_000), type(uint128).max);
    assertLt(a0, 0);
    assertGt(a1, 0);
    uint256 outAfterFresh = token0.balanceOf(users[0]);
    uint256 inAfterFresh = token1.balanceOf(_getCallerAddress(0));

    vm.warp(block.timestamp + 1 hours + 1);
    _push(creator, 125_000_000); // refresh only base leg; quote remains stale.
    vm.expectRevert();
    _swap(0, users[0], false, _i128ExactIn(100_000), type(uint128).max);
    assertEq(token0.balanceOf(users[0]), outAfterFresh);
    assertEq(token1.balanceOf(_getCallerAddress(0)), inAfterFresh);
  }
}
