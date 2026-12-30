-- Country narrows event searches (Tavily's country parameter). Run after the earlier migrations.

alter table public.profiles add column country text;
