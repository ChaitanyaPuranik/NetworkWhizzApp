import { useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';

import { colors, Field } from '@/components/ui';
import { countryLabel } from '@/lib/places';

/** Searchable dropdown. Only a country from the list can be selected. */
export function CountryPicker({
  value,
  options,
  onChange,
}: {
  value: string;
  options: string[];
  onChange: (value: string) => void;
}) {
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState('');
  const query = search.trim().toLowerCase();
  const matches = options.filter((name) => name.includes(query));

  function toggle() {
    setSearch('');
    setOpen((current) => !current);
  }

  return (
    <View style={styles.wrap}>
      <Text style={styles.label}>Country</Text>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel={`Country: ${value ? countryLabel(value) : 'not selected'}`}
        accessibilityState={{ expanded: open }}
        onPress={toggle}
        style={styles.box}
      >
        <Text style={[styles.value, !value && styles.placeholder]}>
          {value ? countryLabel(value) : 'Select a country'}
        </Text>
        <Text style={styles.placeholder}>{open ? '▲' : '▼'}</Text>
      </Pressable>

      {open ? (
        <View style={styles.menu}>
          <Field label="Search countries" value={search} onChangeText={setSearch} autoFocus />
          <ScrollView style={styles.list} nestedScrollEnabled keyboardShouldPersistTaps="handled">
            {matches.map((name) => (
              <Pressable
                key={name}
                accessibilityRole="button"
                accessibilityState={{ selected: name === value }}
                onPress={() => {
                  onChange(name);
                  toggle();
                }}
                style={styles.option}
              >
                <Text style={[styles.value, name === value && styles.selected]}>
                  {countryLabel(name)}
                </Text>
              </Pressable>
            ))}
            {!matches.length ? <Text style={styles.placeholder}>No matches</Text> : null}
          </ScrollView>
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { gap: 6 },
  label: { fontSize: 14, fontWeight: '600', color: colors.text },
  box: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 11,
  },
  value: { fontSize: 16, color: colors.text },
  placeholder: { fontSize: 16, color: colors.muted },
  selected: { color: colors.primary, fontWeight: '600' },
  menu: { borderWidth: 1, borderColor: colors.border, borderRadius: 10, padding: 10, gap: 8 },
  list: { maxHeight: 220 },
  option: { paddingVertical: 10, paddingHorizontal: 4 },
});
