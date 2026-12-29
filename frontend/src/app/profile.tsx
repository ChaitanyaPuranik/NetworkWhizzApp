import { router } from 'expo-router';
import { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator } from 'react-native';

import { CityPicker } from '@/components/city-picker';
import { CountryPicker } from '@/components/country-picker';
import { TagPicker } from '@/components/tag-picker';
import {
  Button,
  ChoiceGroup,
  colors,
  ErrorText,
  Field,
  Screen,
  Subtitle,
  Title,
} from '@/components/ui';
import { errorMessage } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { searchCompanies } from '@/lib/companies';
import { fetchCountries, type City } from '@/lib/places';
import { fetchProfile, saveProfile, type CareerStage, type EventFormat } from '@/lib/profile';
import {
  CAREER_FIELDS,
  companySuggestions,
  jobTitleSuggestions,
  topicSuggestions,
} from '@/lib/suggestions';

const FORMATS: { value: EventFormat; label: string }[] = [
  { value: 'in_person', label: 'In person' },
  { value: 'online', label: 'Online' },
  { value: 'either', label: 'Either' },
];

const STAGES: { value: CareerStage; label: string }[] = [
  { value: 'student', label: 'Student' },
  { value: 'early', label: 'Early career' },
  { value: 'mid', label: 'Mid career' },
  { value: 'senior', label: 'Senior' },
];

const MAX_TOPICS = 10;
const MIN_TARGETS = 5;
const MAX_TARGETS = 15;

const findCompanies = async (query: string) =>
  (await searchCompanies(query)).map((c) => ({ name: c.name, detail: c.domain }));

const EMPTY = {
  fullName: '',
  college: '',
  experience: '',
  goals: '',
};

export default function ProfileScreen() {
  const { user } = useAuth();
  const userId = user?.id;
  const [form, setForm] = useState(EMPTY);
  const [country, setCountry] = useState('');
  const [city, setCity] = useState<City | null>(null);
  const [careerField, setCareerField] = useState<string[]>([]);
  const [stage, setStage] = useState<CareerStage | null>(null);
  const [topics, setTopics] = useState<string[]>([]);
  const [companies, setCompanies] = useState<string[]>([]);
  const [jobTitles, setJobTitles] = useState<string[]>([]);
  const [countries, setCountries] = useState<string[]>([]);
  const [countriesError, setCountriesError] = useState<string | null>(null);
  const [format, setFormat] = useState<EventFormat | null>(null);
  const [loadState, setLoadState] = useState<'loading' | 'failed' | 'ready'>('loading');
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  // The form stays hidden until this succeeds, so a failed load cannot be saved
  // over an existing profile.
  const load = useCallback(async () => {
    if (!userId) return;
    setLoadState('loading');
    setError(null);
    const { profile, error: loadError } = await fetchProfile();
    if (loadError) {
      setError(loadError);
      setLoadState('failed');
      return;
    }
    if (profile) {
      setForm({
        fullName: profile.full_name ?? '',
        college: profile.college ?? '',
        experience: profile.past_experience ?? '',
        goals: profile.goals ?? '',
      });
      setFormat(profile.event_format ?? null);
      setCountry(profile.country ?? '');
      // Profiles saved before the city list have no city_id and must pick again.
      setCity(
        profile.city_id && profile.region
          ? { id: profile.city_id, name: profile.region, province: profile.province }
          : null,
      );
      setCareerField(profile.career_field ? [profile.career_field] : []);
      setStage(profile.career_stage ?? null);
      setTopics(profile.topics ?? []);
      setCompanies(profile.interested_companies);
      setJobTitles(profile.interested_job_titles);
    }
    setLoadState('ready');
  }, [userId]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    fetchCountries().then(setCountries, (e) => setCountriesError(errorMessage(e)));
  }, []);

  const set = (key: keyof typeof EMPTY) => (value: string) =>
    setForm((current) => ({ ...current, [key]: value }));

  async function onSave() {
    if (!user) return;
    if (!city || !careerField.length || !stage) {
      setError('Fill in your country, city, career field and career stage.');
      return;
    }
    if ([companies, jobTitles].some((l) => l.length < MIN_TARGETS || l.length > MAX_TARGETS)) {
      setError(
        `Pick ${MIN_TARGETS} to ${MAX_TARGETS} target companies and ${MIN_TARGETS} to ${MAX_TARGETS} job titles.`,
      );
      return;
    }

    setError(null);
    setSaving(true);
    const { error: saveError } = await saveProfile({
      full_name: form.fullName.trim() || null,
      city_id: city.id,
      career_field: careerField[0],
      career_stage: stage,
      topics,
      interested_companies: companies,
      interested_job_titles: jobTitles,
      college: form.college.trim() || null,
      past_experience: form.experience.trim() || null,
      goals: form.goals.trim() || null,
      event_format: format,
    });
    setSaving(false);

    if (saveError) setError(saveError);
    else router.replace('/dashboard');
  }

  if (loadState !== 'ready') {
    return (
      <Screen>
        <Title>Your profile</Title>
        {loadState === 'loading' ? (
          <ActivityIndicator size="large" color={colors.primary} />
        ) : (
          <>
            <ErrorText>{error}</ErrorText>
            <Button title="Try again" onPress={load} />
          </>
        )}
        <Button
          title="Go to dashboard"
          variant="secondary"
          onPress={() => router.replace('/dashboard')}
        />
      </Screen>
    );
  }

  return (
    <Screen>
      <Title>Your profile</Title>
      <Subtitle>We use this to find and rank networking events for you.</Subtitle>

      <Field
        label="Full name"
        value={form.fullName}
        onChangeText={set('fullName')}
        autoComplete="name"
      />
      <CountryPicker
        value={country}
        options={countries}
        onChange={(next) => {
          if (next !== country) setCity(null);
          setCountry(next);
        }}
      />
      <ErrorText>{countriesError}</ErrorText>
      <CityPicker key={country} country={country} value={city} onChange={setCity} />
      <TagPicker
        label="Career field"
        selected={careerField}
        onChange={setCareerField}
        popular={CAREER_FIELDS}
        all={CAREER_FIELDS}
        max={1}
      />
      <ChoiceGroup label="Career stage" options={STAGES} value={stage} onChange={setStage} />
      <TagPicker
        label="Topics (optional)"
        selected={topics}
        onChange={setTopics}
        {...topicSuggestions(careerField[0] ?? '')}
        max={MAX_TOPICS}
      />
      <TagPicker
        label="Target companies"
        selected={companies}
        onChange={setCompanies}
        {...companySuggestions(careerField[0] ?? '')}
        search={findCompanies}
        min={MIN_TARGETS}
        max={MAX_TARGETS}
      />
      <TagPicker
        label="Target job titles"
        selected={jobTitles}
        onChange={setJobTitles}
        {...jobTitleSuggestions(careerField[0] ?? '')}
        min={MIN_TARGETS}
        max={MAX_TARGETS}
      />

      <Subtitle>
        Optional: helps us find and rank events. An AI service may process these details.
      </Subtitle>

      <Field label="College" value={form.college} onChangeText={set('college')} />
      <Field
        label="Past experience"
        value={form.experience}
        onChangeText={set('experience')}
        multiline
      />
      <Field label="Goals" value={form.goals} onChangeText={set('goals')} multiline />
      <ChoiceGroup label="Event format" options={FORMATS} value={format} onChange={setFormat} />

      <ErrorText>{error}</ErrorText>
      <Button title="Save profile" onPress={onSave} loading={saving} />
      <Button
        title="Go to dashboard"
        variant="secondary"
        onPress={() => router.replace('/dashboard')}
        disabled={saving}
      />
    </Screen>
  );
}
