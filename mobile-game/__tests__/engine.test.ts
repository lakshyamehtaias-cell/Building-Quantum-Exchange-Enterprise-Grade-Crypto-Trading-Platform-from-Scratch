import { PlayerState } from '../src/game/types';
import { INITIAL_UPGRADES, INITIAL_MARKET_COINS } from '../src/game/constants';
import {
  getUpgradeCost,
  calculateDPS,
  calculateClickPower,
  calculateOfflineEarnings,
  calculateRebirthGains,
  updateMarketPrices,
} from '../src/game/engine';
import { MonetizationService, MONETIZATION_CONFIG } from '../src/services/MonetizationService';

const MOCK_STATE: PlayerState = {
  quantumCash: 1000,
  gems: 50,
  totalMinedLifetime: 5000,
  totalRebirths: 0,
  rebirthMultiplier: 1.0,
  upgrades: { cpu_miner: 2 },
  marketPortfolio: { qtc: 0, btq: 0, ethq: 0, solq: 0 },
  marketRates: INITIAL_MARKET_COINS,
  seasonPass: {
    level: 1,
    xp: 0,
    claimedFree: [],
    claimedPremium: [],
    isPremiumUnlocked: false,
  },
  activeBoostTimer: 0,
  stats: {
    totalTaps: 10,
    adsWatched: 0,
    gemsPurchased: 0,
    usdSpent: 0,
    tradeVolume: 0,
  },
  dailyReward: { streak: 0, lastClaimTimestamp: 0 },
  lastSavedTimestamp: Date.now() - 3600000, // 1 hour ago
};

describe('BlockMiner Engine & Calculations', () => {
  test('getUpgradeCost calculates exponent costs correctly', () => {
    const costLvl0 = getUpgradeCost('cpu_miner', 0);
    const costLvl1 = getUpgradeCost('cpu_miner', 1);

    expect(costLvl0).toBe(15);
    expect(costLvl1).toBe(17); // 15 * 1.15 = 17.25 -> 17
  });

  test('calculateDPS handles upgrades and boost multiplier', () => {
    const normalDPS = calculateDPS(MOCK_STATE);
    expect(normalDPS).toBe(2); // cpu_miner lvl 2 -> 2 * 1 = 2

    const boostedState = { ...MOCK_STATE, activeBoostTimer: Date.now() + 10000 };
    const boostedDPS = calculateDPS(boostedState);
    expect(boostedDPS).toBe(4); // 2 * 2x boost = 4
  });

  test('calculateOfflineEarnings calculates offline production capped at 12 hours', () => {
    const now = Date.now();
    const res = calculateOfflineEarnings(MOCK_STATE, now);

    expect(res.elapsedSeconds).toBe(3600);
    expect(res.earnings).toBe(Math.floor(2 * 3600 * 0.8)); // 5760
  });

  test('calculateRebirthGains enforces minimum lifetime requirements', () => {
    const lowState = { ...MOCK_STATE, totalMinedLifetime: 500 };
    const lowRes = calculateRebirthGains(lowState);
    expect(lowRes.canRebirth).toBe(false);

    const highState = { ...MOCK_STATE, totalMinedLifetime: 400000 };
    const highRes = calculateRebirthGains(highState);
    expect(highRes.canRebirth).toBe(true);
    expect(highRes.newMultiplier).toBeGreaterThan(1.0);
  });

  test('updateMarketPrices modifies coin rates', () => {
    const updated = updateMarketPrices(MOCK_STATE);
    expect(updated.marketRates.length).toBe(INITIAL_MARKET_COINS.length);
    expect(updated.marketRates[0].priceHistory.length).toBe(5);
  });
});

describe('Monetization & Payout Service', () => {
  test('IAP products catalog matches specifications', () => {
    expect(MONETIZATION_CONFIG.iapProducts.length).toBe(4);
    expect(MONETIZATION_CONFIG.payoutPartners.length).toBeGreaterThanOrEqual(3);
  });

  test('MonetizationService shows rewarded ads and grants callbacks', async () => {
    let rewardGranted = false;
    const success = await MonetizationService.showRewardedAd(() => {
      rewardGranted = true;
    });

    expect(success).toBe(true);
    expect(rewardGranted).toBe(true);
  });

  test('MonetizationService handles IAP requests', async () => {
    let purchasedId = '';
    await MonetizationService.requestInAppPurchase('com.blockminer.gems.100', (pId) => {
      purchasedId = pId;
    });

    expect(purchasedId).toBe('com.blockminer.gems.100');
  });
});
