import { api, errorMessage } from './api';
import { getAccessToken } from './session';

/** A saved event. Dates are YYYY-MM-DD. */
export type Event = {
  id: number;
  name: string;
  start_date: string;
  location: string;
  url: string;
  apply_deadline: string | null;
};

export async function fetchEvents() {
  try {
    const events = await api<Event[]>('/events', { token: await getAccessToken() });
    return { events, error: null };
  } catch (error) {
    return { events: null, error: errorMessage(error) };
  }
}

/** Searches the web with the saved profile. Can take a couple of minutes. */
export async function refreshEvents() {
  try {
    const result = await api<{ found: number; added: number }>('/events/refresh', {
      method: 'POST',
      token: await getAccessToken(),
      timeoutMs: 240000,
    });
    return { ...result, error: null };
  } catch (error) {
    return { found: 0, added: 0, error: errorMessage(error) };
  }
}

/** A YYYY-MM-DD date as local midnight; `new Date(text)` would read it as UTC. */
export function toDate(value: string) {
  const [year, month, day] = value.split('-').map(Number);
  return new Date(year, month - 1, day);
}

/** Page titles often carry a site name or repeat the date, which the card already shows. */
export function shortName(name: string) {
  const short = name
    .split('|')[0]
    .replace(/\s*[-–—]\s*(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? \d{1,2},? \d{4}\s*$/i, '')
    .trim();
  return short || name;
}

export function startsWithin(event: Event, days: number) {
  const end = new Date();
  end.setDate(end.getDate() + days);
  return toDate(event.start_date) <= end;
}

/** Sections for a list, keeping the order the events came in (soonest first). */
export function groupByMonth(events: Event[]) {
  const sections: { title: string; data: Event[] }[] = [];
  for (const event of events) {
    const title = toDate(event.start_date).toLocaleDateString(undefined, {
      month: 'long',
      year: 'numeric',
    });
    const last = sections[sections.length - 1];
    if (last?.title === title) last.data.push(event);
    else sections.push({ title, data: [event] });
  }
  return sections;
}
