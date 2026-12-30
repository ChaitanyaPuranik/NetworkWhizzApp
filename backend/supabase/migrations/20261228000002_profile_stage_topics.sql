-- Career stage and topics, used to pick event search terms. Run after the earlier migrations.

alter table public.profiles
  add column career_stage text
    check (career_stage in ('student', 'early', 'mid', 'senior')),
  add column topics text[] not null default '{}';
