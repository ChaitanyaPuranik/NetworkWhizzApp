import { api } from './api';

export type City = { id: number; name: string; province: string | null };

export const fetchCountries = () => api<string[]>('/places/countries');

export const searchCities = (country: string, q: string) =>
  api<City[]>(`/places/cities?country=${encodeURIComponent(country)}&q=${encodeURIComponent(q)}`);

/** "united arab emirates" -> "United Arab Emirates" */
export function countryLabel(name: string) {
  return name.replace(/(^|[\s(.-])(?!and\b|of\b|the\b)([a-z])/g, (_, lead, c) => lead + c.toUpperCase());
}
