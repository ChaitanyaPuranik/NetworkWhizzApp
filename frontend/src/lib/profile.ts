import { api, errorMessage } from './api';
import { getAccessToken } from './session';

export type EventFormat = 'online' | 'in_person' | 'either';
export type CareerStage = 'student' | 'early' | 'mid' | 'senior';

/** A user's networking profile. `region` holds the user's city. */
export type Profile = {
  full_name: string | null;
  region: string | null;
  province: string | null;
  country: string | null;
  city_id: number | null;
  career_field: string | null;
  career_stage: CareerStage | null;
  topics: string[];
  interested_companies: string[];
  interested_job_titles: string[];
  college: string | null;
  past_experience: string | null;
  goals: string | null;
  event_format: EventFormat | null;
};

/** Returns a null profile when the user has none yet. */
export async function fetchProfile() {
  try {
    const profile = await api<Profile | null>('/profile', { token: await getAccessToken() });
    return { profile, error: null };
  } catch (error) {
    return { profile: null, error: errorMessage(error) };
  }
}

/** The server fills region, province and country from city_id. */
export type ProfileUpdate = Omit<Profile, 'region' | 'province' | 'country'>;

export async function saveProfile(profile: ProfileUpdate) {
  try {
    await api('/profile', { method: 'PUT', body: profile, token: await getAccessToken() });
    return { error: null };
  } catch (error) {
    return { error: errorMessage(error) };
  }
}
