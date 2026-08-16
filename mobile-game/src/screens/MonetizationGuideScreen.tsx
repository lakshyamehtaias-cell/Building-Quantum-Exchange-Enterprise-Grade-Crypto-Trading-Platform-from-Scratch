import React from 'react';
import { View, Text, ScrollView, StyleSheet } from 'react-native';
import { MONETIZATION_CONFIG } from '../services/MonetizationService';

export const MonetizationGuideScreen: React.FC = () => {
  return (
    <ScrollView style={styles.container}>
      <View style={styles.headerBox}>
        <Text style={styles.headerTitle}>💰 MONETIZATION & PAYOUT GUIDE</Text>
        <Text style={styles.subTitle}>How to configure AdMob, RevenueCat & receive real bank payouts</Text>
      </View>

      {/* Step 1 */}
      <View style={styles.stepCard}>
        <Text style={styles.stepNumber}>STEP 1</Text>
        <Text style={styles.stepTitle}>Setup Ad Networks (Google AdMob & Unity Ads)</Text>
        <Text style={styles.stepText}>
          1. Create a Google AdMob account at <Text style={styles.linkText}>admob.google.com</Text>{'\n'}
          2. Register your iOS and Android app IDs.{'\n'}
          3. Generate Rewarded Video Ad Units and replace the placeholder IDs in <Text style={styles.codeText}>src/services/MonetizationService.ts</Text>.{'\n'}
          4. Install <Text style={styles.codeText}>react-native-google-mobile-ads</Text> for native mobile builds.
        </Text>
      </View>

      {/* Step 2 */}
      <View style={styles.stepCard}>
        <Text style={styles.stepNumber}>STEP 2</Text>
        <Text style={styles.stepTitle}>Configure Store Billing & In-App Purchases</Text>
        <Text style={styles.stepText}>
          1. Setup Apple Developer Program ($99/yr) & Google Play Console ($25 one-time).{'\n'}
          2. Add the consumable In-App Purchases in App Store Connect & Play Console using matching Product IDs (e.g., <Text style={styles.codeText}>com.blockminer.gems.100</Text>).{'\n'}
          3. Integrate RevenueCat (<Text style={styles.codeText}>react-native-purchases</Text>) or <Text style={styles.codeText}>react-native-iap</Text> for cross-platform receipt validation.
        </Text>
      </View>

      {/* Step 3 */}
      <View style={styles.stepCard}>
        <Text style={styles.stepNumber}>STEP 3</Text>
        <Text style={styles.stepTitle}>Payout Thresholds & Direct Banking</Text>
        <Text style={styles.stepText}>
          Once published, ad networks and store platforms deposit earnings directly into your registered bank account:
        </Text>

        {MONETIZATION_CONFIG.payoutPartners.map((partner, idx) => (
          <View key={idx} style={styles.partnerBox}>
            <Text style={styles.partnerName}>{partner.name}</Text>
            <Text style={styles.partnerDetail}>Type: {partner.type}</Text>
            <Text style={styles.partnerDetail}>Min Payout Threshold: <Text style={styles.highlight}>{partner.payoutThreshold}</Text></Text>
            <Text style={styles.partnerDetail}>Frequency: {partner.paymentFrequency}</Text>
            <Text style={styles.partnerDetail}>Payout Method: {partner.supportedPayoutMethods.join(', ')}</Text>
          </View>
        ))}
      </View>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#0B0E14', padding: 16 },
  headerBox: { backgroundColor: '#161B22', padding: 16, borderRadius: 12, marginBottom: 16, borderWidth: 1, borderColor: '#238636' },
  headerTitle: { color: '#00FF66', fontSize: 16, fontWeight: 'bold' },
  subTitle: { color: '#8B949E', fontSize: 11, marginTop: 4 },
  stepCard: { backgroundColor: '#161B22', padding: 14, borderRadius: 12, marginBottom: 12, borderWidth: 1, borderColor: '#30363D' },
  stepNumber: { color: '#00F0FF', fontSize: 10, fontWeight: 'bold' },
  stepTitle: { color: '#FFFFFF', fontSize: 14, fontWeight: 'bold', marginVertical: 4 },
  stepText: { color: '#8B949E', fontSize: 11, lineHeight: 18 },
  linkText: { color: '#58A6FF', fontWeight: 'bold' },
  codeText: { color: '#FFB800', fontFamily: 'monospace', fontSize: 10 },
  partnerBox: { backgroundColor: '#0B0E14', padding: 10, borderRadius: 8, marginTop: 8, borderWidth: 1, borderColor: '#21262D' },
  partnerName: { color: '#00F0FF', fontWeight: 'bold', fontSize: 12 },
  partnerDetail: { color: '#8B949E', fontSize: 10, marginTop: 2 },
  highlight: { color: '#00FF66', fontWeight: 'bold' },
});
