export interface UpgradeConfig {
  id: string;
  name: string;
  description: string;
  baseCost: number;
  costMultiplier: number;
  baseDPS: number; // Hashes per second added
  baseClickPower: number; // Click power added
  category: 'rig' | 'chip' | 'datacenter' | 'bot';
  icon: string;
}

export interface CryptoCoin {
  id: string;
  symbol: string;
  name: string;
  basePrice: number; // in Quantum Cash
  currentPrice: number;
  priceChangePercent: number;
  priceHistory: number[];
  color: string;
}

export interface SeasonPassReward {
  level: number;
  requiredXP: number;
  freeReward: { type: 'coins' | 'gems' | 'boost'; amount: number; label: string };
  premiumReward: { type: 'coins' | 'gems' | 'boost' | 'multiplier'; amount: number; label: string };
}

export interface PlayerState {
  quantumCash: number;
  gems: number;
  totalMinedLifetime: number;
  totalRebirths: number;
  rebirthMultiplier: number;
  upgrades: Record<string, number>; // upgradeId -> level owned
  marketPortfolio: Record<string, number>; // coinId -> amount owned
  marketRates: CryptoCoin[];
  seasonPass: {
    level: number;
    xp: number;
    claimedFree: number[];
    claimedPremium: number[];
    isPremiumUnlocked: boolean;
  };
  activeBoostTimer: number; // epoch timestamp when 2x ad boost expires
  stats: {
    totalTaps: number;
    adsWatched: number;
    gemsPurchased: number;
    usdSpent: number;
    tradeVolume: number;
  };
  dailyReward: {
    streak: number;
    lastClaimTimestamp: number;
  };
  lastSavedTimestamp: number;
}
