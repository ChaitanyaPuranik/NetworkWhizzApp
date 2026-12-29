import { useEffect, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { colors, ErrorText, Field } from '@/components/ui';
import { errorMessage } from '@/lib/api';
import { searchCities, type City } from '@/lib/places';

const cityLabel = (city: City) => (city.province ? `${city.name}, ${city.province}` : city.name);

/** Type to search the cities of the selected country, then tap one. */
export function CityPicker({
  country,
  value,
  onChange,
}: {
  country: string;
  value: City | null;
  onChange: (city: City | null) => void;
}) {
  const [search, setSearch] = useState('');
  const [results, setResults] = useState<City[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const query = search.trim();

  useEffect(() => {
    setResults(null);
    setError(null);
    if (!country || query.length < 2) return;
    let stale = false;
    // Wait for a pause in typing before asking the server.
    const timer = setTimeout(() => {
      searchCities(country, query).then(
        (cities) => !stale && setResults(cities),
        (e) => !stale && setError(errorMessage(e)),
      );
    }, 300);
    return () => {
      stale = true;
      clearTimeout(timer);
    };
  }, [country, query]);

  return (
    <View style={styles.wrap}>
      <Field
        label="City"
        value={value ? cityLabel(value) : search}
        onChangeText={(text) => {
          // Editing a chosen city starts a new search.
          onChange(null);
          setSearch(value ? '' : text);
        }}
        editable={!!country}
        placeholder={country ? 'Start typing your city' : 'Select a country first'}
        hint="City data © GeoNames (CC BY 4.0)"
        maxLength={80}
      />
      <ErrorText>{error}</ErrorText>
      {!value && results ? (
        <View style={styles.menu}>
          {results.map((city) => (
            <Pressable
              key={city.id}
              accessibilityRole="button"
              onPress={() => {
                onChange(city);
                setSearch('');
              }}
              style={styles.option}
            >
              <Text style={styles.text}>{cityLabel(city)}</Text>
            </Pressable>
          ))}
          {!results.length ? (
            <Text style={styles.empty}>No city found. Try the nearest larger one.</Text>
          ) : null}
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { gap: 6 },
  menu: { borderWidth: 1, borderColor: colors.border, borderRadius: 10, paddingHorizontal: 10 },
  option: { paddingVertical: 10 },
  text: { fontSize: 16, color: colors.text },
  empty: { fontSize: 14, color: colors.muted, paddingVertical: 10 },
});
