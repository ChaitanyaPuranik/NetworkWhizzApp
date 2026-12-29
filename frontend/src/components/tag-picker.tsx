import { useEffect, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { colors, Field } from '@/components/ui';

const SHOWN = 12;

/** A suggestion from the server. `detail` tells apart entries with similar names. */
type Found = { name: string; detail: string };

/** Pick `min` to `max` values from suggestions, search them, or add your own. */
export function TagPicker({
  label,
  selected,
  onChange,
  popular,
  all,
  min = 0,
  max,
  search: searchServer,
}: {
  label: string;
  selected: string[];
  onChange: (selected: string[]) => void;
  popular: string[];
  all: string[];
  /** Only shown as a hint; the form enforces it. */
  min?: number;
  max: number;
  /** Looks up more suggestions as the user types. Must keep the same identity. */
  search?: (query: string) => Promise<Found[]>;
}) {
  const [search, setSearch] = useState('');
  const typed = search.trim();
  const query = typed.toLowerCase();
  const [found, setFound] = useState<{ query: string; results: Found[] } | null>(null);

  useEffect(() => {
    if (!searchServer || query.length < 2) return;
    let stale = false;
    // Wait for a pause in typing before asking the server.
    const timer = setTimeout(() => {
      // If it fails, the built-in suggestions and "Add" still work.
      searchServer(query).then(
        (results) => !stale && setFound({ query, results }),
        () => {},
      );
    }, 300);
    return () => {
      stale = true;
      clearTimeout(timer);
    };
  }, [searchServer, query]);
  const chosen = new Set(selected.map((s) => s.toLowerCase()));
  // With nothing typed, show the popular ones for this career field.
  const source = query ? all : popular.length ? popular : all;
  const matches = source
    .filter((s) => !chosen.has(s.toLowerCase()) && s.toLowerCase().includes(query))
    .slice(0, SHOWN);
  // Server results for the current text, minus names already on screen.
  const listed = new Set(matches.map((s) => s.toLowerCase()));
  const remote = (found?.query === query ? found.results : []).filter((r) => {
    const name = r.name.toLowerCase();
    if (chosen.has(name) || listed.has(name)) return false;
    listed.add(name);
    return true;
  });
  const canAdd =
    query !== '' &&
    !chosen.has(query) &&
    !listed.has(query) &&
    !all.some((s) => s.toLowerCase() === query);
  // A single-choice picker replaces its value instead of filling up.
  const full = max > 1 && selected.length >= max;

  function add(value: string) {
    onChange(max === 1 ? [value] : [...selected, value]);
    setSearch('');
  }

  function chip(text: string, onPress: () => void, isSelected = false, hint = 'Add') {
    return (
      <Pressable
        key={text}
        accessibilityRole="button"
        accessibilityLabel={`${hint} ${text}`}
        onPress={onPress}
        style={[styles.chip, isSelected && styles.chipSelected]}
      >
        <Text style={[styles.chipText, isSelected && styles.chipTextSelected]}>
          {isSelected ? `${text}  ✕` : text}
        </Text>
      </Pressable>
    );
  }

  return (
    <View style={styles.wrap}>
      <Text style={styles.label}>
        {label}
        {max > 1 ? ` (${selected.length}/${max})` : ''}
        {selected.length < min ? `: pick at least ${min}` : ''}
      </Text>
      {selected.length ? (
        <View style={styles.chips}>
          {selected.map((value) =>
            chip(value, () => onChange(selected.filter((s) => s !== value)), true, 'Remove'),
          )}
        </View>
      ) : null}
      {full ? null : (
        <>
          <Field
            label={`Search ${label.toLowerCase()}`}
            value={search}
            onChangeText={setSearch}
            maxLength={80}
          />
          <View style={styles.chips}>
            {matches.map((value) => chip(value, () => add(value)))}
            {remote.map((r) => chip(`${r.name} · ${r.detail}`, () => add(r.name)))}
            {canAdd ? chip(`Add "${typed}"`, () => add(typed), false, '') : null}
          </View>
        </>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { gap: 8 },
  label: { fontSize: 14, fontWeight: '600', color: colors.text },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  chip: {
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: 999,
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  chipSelected: { backgroundColor: colors.primary, borderColor: colors.primary },
  chipText: { fontSize: 14, color: colors.text },
  chipTextSelected: { color: '#fff', fontWeight: '600' },
});
