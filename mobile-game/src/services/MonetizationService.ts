export interface AdUnitConfig {
  adMobUnitIdIOS: string;
  adMobUnitIdAndroid: string;
  testUnitId: string;
}

export interface IAPProductConfig {
  productId: string;
  type: 'consumable' | 'non_consumable' | 'subscription';
  title: string;
  priceUSD: number;
  gemsAmount: number;
  description: string;
}

export const MONETIZATION_CONFIG = {
  adMob: {
    rewardedVideoId: 'ca-app-pub-3940256099942544/5224354917', // Test AdMob ID
    interstitialId: 'ca-app-pub-3940256099942544/1033173712',
    bannerId: 'ca-app-pub-3940256099942544/6300978111',
  },
  iapProducts: [
    {
      productId: 'com.blockminer.gems.100',
      type: 'consumable',
      title: 'Pile of Gems',
      priceUSD: 0.99,
      gemsAmount: 100,
      description: '100 Quantum Gems for instant boosts.',
    },
    {
      productId: 'com.blockminer.gems.550',
      type: 'consumable',
      title: 'Bag of Gems',
      priceUSD: 4.99,
      gemsAmount: 550,
      description: '550 Quantum Gems (10% Bonus value).',
    },
    {
      productId: 'com.blockminer.gems.1200',
      type: 'consumable',
      title: 'Chest of Gems',
      priceUSD: 9.99,
      gemsAmount: 1200,
      description: '1,200 Quantum Gems (20% Bonus value).',
    },
    {
      productId: 'com.blockminer.gems.3000',
      type: 'consumable',
      title: 'Vault of Gems',
      priceUSD: 19.99,
      gemsAmount: 3000,
      description: '3,000 Quantum Gems (50% Bonus value).',
    },
  ] as IAPProductConfig[],
  payoutPartners: [
    {
      name: 'Google Play Console & AdMob',
      type: 'Ads & In-App Purchases',
      payoutThreshold: '$100',
      paymentFrequency: 'Monthly (21st-26th)',
      supportedPayoutMethods: ['Direct Bank Wire (ACH/SWIFT)', 'Direct Deposit'],
    },
    {
      name: 'Apple App Store Connect',
      type: 'In-App Purchases',
      payoutThreshold: '$150',
      paymentFrequency: 'Monthly (45 days post-month end)',
      supportedPayoutMethods: ['Direct Wire Transfer', 'Bank Deposit'],
    },
    {
      name: 'Unity Ads / AppLovin MAX',
      type: 'Rewarded & Interstitial Video Ads',
      payoutThreshold: '$100',
      paymentFrequency: 'Monthly (NET 30 / NET 60)',
      supportedPayoutMethods: ['PayPal', 'Wire Transfer', 'eCheck'],
    },
  ],
};

/**
 * Service providing hooks and integration patterns for React Native AdMob & RevenueCat / IAP SDKs.
 */
export class MonetizationService {
  /**
   * Simulates or triggers showing a rewarded ad.
   * In a production build with `react-native-google-mobile-ads`, this invokes `RewardedAd.show()`.
   */
  static async showRewardedAd(onRewardGranted: () => void, onAdFailed?: (reason: string) => void): Promise<boolean> {
    try {
      // Simulate network ad fetch delay for realistic user experience
      await new Promise((resolve) => setTimeout(resolve, 1500));
      onRewardGranted();
      return true;
    } catch (error) {
      if (onAdFailed) onAdFailed('Ad failed to load or user closed prematurely.');
      return false;
    }
  }

  /**
   * Simulates or processes an In-App Purchase via `react-native-iap` or `react-native-purchases` (RevenueCat).
   */
  static async requestInAppPurchase(
    productId: string,
    onSuccess: (productId: string, price: number) => void,
    onError?: (error: string) => void
  ) {
    const product = MONETIZATION_CONFIG.iapProducts.find((p) => p.productId === productId);
    if (!product) {
      if (onError) onError('Invalid product identifier.');
      return;
    }

    try {
      // Simulate store checkout delay
      await new Promise((resolve) => setTimeout(resolve, 1200));
      onSuccess(product.productId, product.priceUSD);
    } catch (err) {
      if (onError) onError('Payment processing failed or cancelled by user.');
    }
  }
}
