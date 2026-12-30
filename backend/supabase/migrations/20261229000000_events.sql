-- Events found for a user. A shared table for all users replaces this later.
create table public.events (
  id bigint generated always as identity primary key,
  user_id uuid not null references auth.users (id) on delete cascade,
  name text not null,
  start_date date not null,
  location text not null,
  url text not null check (url ~* '^https?://'),
  apply_deadline date,
  expires_on date generated always as (coalesce(apply_deadline, start_date)) stored,
  found_at timestamptz not null default now(),
  unique (user_id, url, name, start_date)
);

alter table public.events enable row level security;

-- Users can only read their own events. Nothing is written with a user's token.
create policy "Users can view their own events"
  on public.events for select
  to authenticated
  using ((select auth.uid()) = user_id);

revoke all on public.events from anon, authenticated;
grant select on public.events to authenticated;
