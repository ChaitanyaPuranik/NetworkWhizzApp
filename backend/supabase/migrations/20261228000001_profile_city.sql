-- The city picked in the profile form. region holds its name; province and country come with it.

alter table public.profiles
  add column province text,
  add column city_id bigint;
