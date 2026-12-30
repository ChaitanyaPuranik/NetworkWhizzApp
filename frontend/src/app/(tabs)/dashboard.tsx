import { useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import {
  ActivityIndicator,
  Pressable,
  RefreshControl,
  SectionList,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { EventCard } from '@/components/event-card';
import { Button, colors, ErrorText, InfoText } from '@/components/ui';
import { fetchEvents, groupByMonth, refreshEvents, startsWithin, type Event } from '@/lib/events';
import { fetchProfile } from '@/lib/profile';

const FILTERS = [
  { label: 'All', days: null },
  { label: 'Next 30 days', days: 30 },
];

export default function DashboardScreen() {
  const [events, setEvents] = useState<Event[] | null>(null);
  const [name, setName] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [days, setDays] = useState<number | null>(null);
  const [searching, setSearching] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    const [result, { profile }] = await Promise.all([fetchEvents(), fetchProfile()]);
    if (result.events) setEvents(result.events);
    // The name is only for the greeting, so a failure to load it is not reported.
    if (profile) setName(profile.full_name?.trim().split(/\s+/)[0] ?? '');
    setError(result.error);
    setLoading(false);
  }, []);

  // Reloads each time the tab is shown.
  useFocusEffect(
    useCallback(() => {
      load();
    }, [load]),
  );

  async function onSearch() {
    setSearching(true);
    setSearchError(null);
    setNotice(null);
    const result = await refreshEvents();
    if (result.error) setSearchError(result.error);
    else {
      setNotice(
        result.added
          ? `Added ${result.added} ${result.added === 1 ? 'event' : 'events'}.`
          : 'No new events found.',
      );
      await load();
    }
    setSearching(false);
  }

  const shown = (events ?? []).filter((e) => days === null || startsWithin(e, days));

  const header = (
    <View style={styles.header}>
      <Text style={styles.greeting}>{name ? `Hi, ${name}` : 'Hi there'}</Text>
      <Text style={styles.title}>Your events</Text>
      {events ? (
        <Text style={styles.count}>
          {shown.length} upcoming {shown.length === 1 ? 'event' : 'events'}
        </Text>
      ) : null}

      <View style={styles.search}>
        <Button title="Find events" onPress={onSearch} loading={searching} />
        {searching ? (
          <Text style={styles.count}>Searching the web. This can take a couple of minutes.</Text>
        ) : null}
        <InfoText>{notice}</InfoText>
        <ErrorText>{searchError}</ErrorText>
      </View>

      <View style={styles.filters}>
        {FILTERS.map((filter) => {
          const selected = filter.days === days;
          return (
            <Pressable
              key={filter.label}
              accessibilityRole="button"
              accessibilityState={{ selected }}
              onPress={() => setDays(filter.days)}
              style={[styles.filter, selected && styles.filterSelected]}
            >
              <Text style={[styles.filterText, selected && styles.filterTextSelected]}>
                {filter.label}
              </Text>
            </Pressable>
          );
        })}
      </View>

      <ErrorText>{error}</ErrorText>
      {error ? <Button title="Try again" onPress={load} loading={loading} /> : null}
    </View>
  );

  const empty = () => {
    if (!events) {
      return loading ? <ActivityIndicator size="large" color={colors.primary} /> : null;
    }
    return (
      <View style={styles.empty}>
        <Text style={styles.emptyTitle}>No events found</Text>
        <Text style={styles.count}>
          {days === null ? 'There are no upcoming events yet.' : 'Try showing all events.'}
        </Text>
      </View>
    );
  };

  return (
    <SafeAreaView style={styles.safe} edges={['top', 'left', 'right']}>
      <SectionList
        sections={groupByMonth(shown)}
        keyExtractor={(event) => String(event.id)}
        renderItem={({ item }) => <EventCard event={item} />}
        renderSectionHeader={({ section }) => <Text style={styles.month}>{section.title}</Text>}
        ListHeaderComponent={header}
        ListEmptyComponent={empty() ?? undefined}
        contentContainerStyle={styles.content}
        ItemSeparatorComponent={() => <View style={styles.gap} />}
        stickySectionHeadersEnabled={false}
        // Pull to refresh, on phones.
        refreshControl={<RefreshControl refreshing={loading && !!events} onRefresh={load} />}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.bg },
  content: { width: '100%', maxWidth: 560, alignSelf: 'center', padding: 20 },
  header: { gap: 6, marginBottom: 4 },
  greeting: { fontSize: 15, color: colors.muted },
  title: { fontSize: 28, fontWeight: '700', color: colors.text },
  count: { fontSize: 14, color: colors.muted },
  search: { gap: 6, marginTop: 8 },
  filters: { flexDirection: 'row', gap: 8, marginTop: 8 },
  filter: {
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 999,
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.card,
  },
  filterSelected: { backgroundColor: colors.primary, borderColor: colors.primary },
  filterText: { fontSize: 14, fontWeight: '600', color: colors.text },
  filterTextSelected: { color: '#fff' },
  month: { fontSize: 16, fontWeight: '700', color: colors.text, marginTop: 20, marginBottom: 10 },
  gap: { height: 10 },
  empty: { alignItems: 'center', gap: 6, paddingVertical: 48 },
  emptyTitle: { fontSize: 18, fontWeight: '600', color: colors.text },
});
