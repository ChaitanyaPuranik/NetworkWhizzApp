import * as Linking from 'expo-linking';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { colors } from '@/components/ui';
import { shortName, toDate, type Event } from '@/lib/events';

function siteName(url: string) {
  return url.replace(/^https?:\/\/(www\.)?/i, '').split('/')[0];
}

/** One event. Pressing it opens the page it was found on. */
export function EventCard({ event }: { event: Event }) {
  const start = toDate(event.start_date);
  const month = start.toLocaleDateString(undefined, { month: 'short' });

  return (
    <Pressable
      accessibilityRole="link"
      accessibilityHint="Opens the event page"
      // The address came from a web search, so only web links are opened.
      onPress={() => /^https?:\/\//i.test(event.url) && Linking.openURL(event.url)}
      style={({ pressed }) => [styles.card, pressed && { opacity: 0.7 }]}
    >
      <View style={styles.date}>
        <Text style={styles.month}>{month.toUpperCase()}</Text>
        <Text style={styles.day}>{start.getDate()}</Text>
      </View>

      <View style={styles.details}>
        <Text style={styles.name}>{shortName(event.name)}</Text>
        <Text style={styles.meta}>{event.location}</Text>
        {event.apply_deadline ? (
          <Text style={styles.deadline}>
            Apply by {toDate(event.apply_deadline).toLocaleDateString()}
          </Text>
        ) : null}
        <Text style={styles.link}>View on {siteName(event.url)}</Text>
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    flexDirection: 'row',
    gap: 14,
    padding: 14,
    borderWidth: 1,
    borderColor: '#e2e8f0',
    borderRadius: 12,
    backgroundColor: colors.card,
  },
  date: {
    width: 56,
    alignItems: 'center',
    alignSelf: 'flex-start',
    paddingVertical: 8,
    borderRadius: 10,
    backgroundColor: '#eff6ff',
  },
  month: { fontSize: 12, fontWeight: '700', color: colors.primaryDark },
  day: { fontSize: 22, fontWeight: '700', color: colors.text },
  details: { flex: 1, gap: 4 },
  name: { fontSize: 16, fontWeight: '600', color: colors.text },
  meta: { fontSize: 14, color: colors.muted },
  deadline: { fontSize: 14, color: colors.danger },
  link: { fontSize: 13, fontWeight: '600', color: colors.primary },
});
