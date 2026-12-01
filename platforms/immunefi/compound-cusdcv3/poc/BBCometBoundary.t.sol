// SPDX-License-Identifier: UNLICENSED
pragma solidity 0.8.15;

import "forge-std/Test.sol";
import "../../contracts/CometWithExtendedAssetList.sol";
import "../../contracts/CometExtAssetList.sol";
import "../../contracts/AssetListFactory.sol";
import "../../contracts/test/FaucetToken.sol";
import "../../contracts/test/SimplePriceFeed.sol";

contract BBCometBoundaryTest is Test {
    CometWithExtendedAssetList comet;
    FaucetToken base;
    FaucetToken collateral;
    address alice = address(0xA11CE);
    address bob = address(0xB0B);
    address supplier = address(0xCAFE);

    function setUp() public {
        base = new FaucetToken(0, "Base", 6, "BASE");
        collateral = new FaucetToken(0, "Collateral", 18, "COL");
        SimplePriceFeed basePrice = new SimplePriceFeed(1e8, 8);
        SimplePriceFeed collateralPrice = new SimplePriceFeed(2000e8, 8);
        AssetListFactory listFactory = new AssetListFactory();
        CometExtAssetList ext = new CometExtAssetList(
            CometConfiguration.ExtConfiguration(bytes32("Compound USDC"), bytes32("cUSDCv3")),
            address(listFactory)
        );
        CometConfiguration.AssetConfig[] memory assets = new CometConfiguration.AssetConfig[](1);
        assets[0] = CometConfiguration.AssetConfig({
            asset: address(collateral), priceFeed: address(collateralPrice), decimals: 18,
            borrowCollateralFactor: 8e17, liquidateCollateralFactor: 85e16,
            liquidationFactor: 95e16, supplyCap: 1000000e18
        });
        comet = new CometWithExtendedAssetList(CometConfiguration.Configuration({
            governor: address(this), pauseGuardian: address(this), baseToken: address(base),
            baseTokenPriceFeed: address(basePrice), extensionDelegate: address(ext),
            supplyKink: 8e17, supplyPerYearInterestRateSlopeLow: 3e16,
            supplyPerYearInterestRateSlopeHigh: 4e17, supplyPerYearInterestRateBase: 0,
            borrowKink: 8e17, borrowPerYearInterestRateSlopeLow: 3e16,
            borrowPerYearInterestRateSlopeHigh: 2e17, borrowPerYearInterestRateBase: 1e16,
            storeFrontPriceFactor: 5e17, trackingIndexScale: 1e15,
            baseTrackingSupplySpeed: 0, baseTrackingBorrowSpeed: 0,
            baseMinForRewards: 1e6, baseBorrowMin: 100e6,
            targetReserves: 20_000_000e6, assetConfigs: assets
        }));
        comet.initializeStorage();
        base.allocateTo(supplier, 10_000e6);
        collateral.allocateTo(alice, 1e18);
        vm.startPrank(supplier);
        base.approve(address(comet), type(uint256).max);
        comet.supply(address(base), 10_000e6);
        vm.stopPrank();
        vm.startPrank(alice);
        collateral.approve(address(comet), type(uint256).max);
        comet.supply(address(collateral), 1e18);
        comet.withdraw(address(base), 1_000e6);
        vm.stopPrank();
    }

    function testUnauthorizedManagerCannotMoveBaseOrCollateral() public {
        uint beforeBase = base.balanceOf(bob);
        uint beforeCollateral = collateral.balanceOf(bob);
        uint beforeDebt = comet.borrowBalanceOf(alice);
        uint beforeCometBase = base.balanceOf(address(comet));
        vm.startPrank(bob);
        vm.expectRevert();
        comet.withdrawFrom(alice, bob, address(base), 100e6);
        vm.expectRevert();
        comet.transferAssetFrom(alice, bob, address(collateral), 1e17);
        vm.stopPrank();
        assertEq(base.balanceOf(bob), beforeBase);
        assertEq(collateral.balanceOf(bob), beforeCollateral);
        assertEq(comet.borrowBalanceOf(alice), beforeDebt);
        assertEq(base.balanceOf(address(comet)), beforeCometBase);
        assertEq(CometExt(payable(address(comet))).collateralBalanceOf(alice, address(collateral)), 1e18);
    }

    function testCollateralThresholdRollsBackFailedWithdrawal() public {
        vm.startPrank(alice);
        comet.withdraw(address(collateral), 1e17); // $1,800 collateral, $1,440 borrow limit.
        uint beforeCollateral = collateral.balanceOf(alice);
        uint beforeDebt = comet.borrowBalanceOf(alice);
        uint beforeCometCollateral = collateral.balanceOf(address(comet));
        vm.expectRevert();
        comet.withdraw(address(collateral), 5e17); // $800 remaining borrow limit < $1,000 debt.
        vm.stopPrank();
        assertEq(collateral.balanceOf(alice), beforeCollateral);
        assertEq(comet.borrowBalanceOf(alice), beforeDebt);
        assertEq(collateral.balanceOf(address(comet)), beforeCometCollateral);
        assertEq(CometExt(payable(address(comet))).collateralBalanceOf(alice, address(collateral)), 9e17);
    }

    function testAbsorbThenBuyCollateralPreservesCustody() public {
        // A controlled local price change makes Alice liquidatable; no production oracle is modified.
        SimplePriceFeed feed = SimplePriceFeed(comet.getAssetInfo(0).priceFeed);
        feed.setRoundData(1, 1000e8, block.timestamp, block.timestamp, 1);
        assertTrue(comet.isLiquidatable(alice));
        address[] memory accounts = new address[](1);
        accounts[0] = alice;
        comet.absorb(bob, accounts);
        assertEq(comet.borrowBalanceOf(alice), 0);
        assertEq(comet.getCollateralReserves(address(collateral)), 1e18);

        base.allocateTo(bob, 900e6);
        vm.startPrank(bob);
        base.approve(address(comet), type(uint256).max);
        uint quote = comet.quoteCollateral(address(collateral), 900e6);
        uint preBase = base.balanceOf(bob);
        uint preCollateral = collateral.balanceOf(bob);
        uint preReserveCollateral = comet.getCollateralReserves(address(collateral));
        vm.expectRevert();
        comet.buyCollateral(address(collateral), quote + 1, 900e6, bob);
        assertEq(base.balanceOf(bob), preBase);
        assertEq(collateral.balanceOf(bob), preCollateral);
        assertEq(comet.getCollateralReserves(address(collateral)), preReserveCollateral);

        comet.buyCollateral(address(collateral), quote, 900e6, bob);
        vm.stopPrank();
        assertEq(base.balanceOf(bob), preBase - 900e6);
        assertEq(collateral.balanceOf(bob), preCollateral + quote);
        assertEq(comet.getCollateralReserves(address(collateral)), preReserveCollateral - quote);
    }

    function testStaleBorrowIndexCollateralWithdrawalControl() public {
        vm.warp(block.timestamp + 30 * 365 days);
        uint currentDebt = comet.borrowBalanceOf(alice);
        assertGt(currentDebt, 1_280e6);

        uint snapshot = vm.snapshot();
        comet.accrueAccount(alice);
        vm.prank(alice);
        vm.expectRevert();
        comet.withdraw(address(collateral), 2e17);
        assertEq(CometExt(payable(address(comet))).collateralBalanceOf(alice, address(collateral)), 1e18);

        vm.revertTo(snapshot);
        vm.prank(alice);
        comet.withdraw(address(collateral), 2e17);
        assertEq(CometExt(payable(address(comet))).collateralBalanceOf(alice, address(collateral)), 8e17);
        comet.accrueAccount(alice);
        assertFalse(comet.isBorrowCollateralized(alice));
        assertTrue(comet.isLiquidatable(alice));
    }
}
