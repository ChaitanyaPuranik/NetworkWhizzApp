import { api } from './api';
import { getAccessToken } from './session';

export type Company = { name: string; domain: string };

export async function searchCompanies(q: string) {
  return api<Company[]>(`/companies/search?q=${encodeURIComponent(q)}`, {
    token: await getAccessToken(),
  });
}
