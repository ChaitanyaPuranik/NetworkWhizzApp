-- Optional preference used to rank events. Run after 20261126000000_profiles.sql.

alter table public.profiles
  add column event_format text
  check (event_format in ('online', 'in_person', 'either'));
