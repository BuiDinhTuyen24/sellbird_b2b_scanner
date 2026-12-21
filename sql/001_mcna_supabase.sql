sql
-- MCNA Supabase migration
-- Run once in the Supabase SQL Editor before starting the MCNA worker.
-- RLS intentionally remains disabled for the initial deployment.
-- Only the backend service_role should access these tables and RPCs.

begin;

-- =========================================================
-- 1. Tables
-- =========================================================

create table if not exists public.mcna_leads (
    id bigint generated always as identity primary key,
    url text not null unique,
    company text not null,
    domain text not null default '',
    title text not null,
    snippet text not null default '',
    evidence text not null default '',
    topic text not null,
    contact_email text not null,
    score integer not null,
    detected_at timestamptz not null,
    approved_at timestamptz not null default now(),
    email_status text not null default 'pending'
      check (email_status in (
        'pending', 'sending', 'sent', 'failed', 'uncertain'
      )),
    sent_at timestamptz,
    updated_at timestamptz not null default now()
);

create table if not exists public.mcna_activities (
    id bigint generated always as identity primary key,
    lead_id bigint not null
      references public.mcna_leads(id) on delete cascade,
    kind text not null,
    detail text not null default '',
    created_at timestamptz not null default now()
);

create index if not exists mcna_activities_lead_idx
    on public.mcna_activities(lead_id);

-- =========================================================
-- 2. Permissions
-- =========================================================

-- RLS intentionally not enabled in this initial version.
-- Do not expose the service_role key to browsers or clients.

revoke all on table public.mcna_leads
    from public, anon, authenticated;

revoke all on table public.mcna_activities
    from public, anon, authenticated;

grant usage on schema public to service_role;

grant all on table public.mcna_leads to service_role;
grant all on table public.mcna_activities to service_role;

-- =========================================================
-- 3. Approve a lead
-- =========================================================

create or replace function public.mcna_approve(p_lead jsonb)
returns jsonb
language plpgsql
set search_path = pg_catalog, public
as $$
declare
    v public.mcna_leads;
    inserted_id bigint;
    v_evidence text;
begin
    if p_lead is null or jsonb_typeof(p_lead) <> 'object' then
        raise exception 'Lead payload must be a JSON object';
    end if;

    if nullif(btrim(p_lead->>'url'), '') is null then
        raise exception 'Lead URL is required';
    end if;

    if nullif(btrim(p_lead->>'company'), '') is null then
        raise exception 'Lead company is required';
    end if;

    if nullif(btrim(p_lead->>'title'), '') is null then
        raise exception 'Lead title is required';
    end if;

    if nullif(btrim(p_lead->>'topic'), '') is null then
        raise exception 'Lead topic is required';
    end if;

    if nullif(btrim(p_lead->>'contact_email'), '') is null then
        raise exception 'Lead contact_email is required';
    end if;

    if nullif(btrim(p_lead->>'detected_at'), '') is null then
        raise exception 'Lead detected_at is required';
    end if;

    v_evidence := coalesce(
        nullif(p_lead->>'evidence', ''),
        nullif(p_lead->>'quote', ''),
        ''
    );

    insert into public.mcna_leads (
        url,
        company,
        domain,
        title,
        snippet,
        evidence,
        topic,
        contact_email,
        score,
        detected_at
    )
    values (
        btrim(p_lead->>'url'),
        btrim(p_lead->>'company'),
        coalesce(p_lead->>'domain', ''),
        btrim(p_lead->>'title'),
        coalesce(p_lead->>'snippet', ''),
        v_evidence,
        btrim(p_lead->>'topic'),
        btrim(p_lead->>'contact_email'),
        case
            when coalesce(p_lead->>'score', '') ~ '^-?[0-9]+$'
                and (p_lead->>'score')::numeric
                    between -2147483648 and 2147483647
            then (p_lead->>'score')::integer
            else 0
        end,
        (p_lead->>'detected_at')::timestamptz
    )
    on conflict (url) do nothing
    returning id into inserted_id;

    select *
    into strict v
    from public.mcna_leads
    where url = btrim(p_lead->>'url');

    if inserted_id is not null then
        insert into public.mcna_activities (
            lead_id, kind, detail
        )
        values (
            v.id, 'approved', 'Lead approved through Telegram'
        );
    end if;

    return to_jsonb(v);
end;
$$;

-- =========================================================
-- 4. Get a lead by URL
-- =========================================================

create or replace function public.mcna_get(p_url text)
returns jsonb
language sql
stable
set search_path = pg_catalog, public
as $$
    select to_jsonb(l)
    from public.mcna_leads l
    where l.url = p_url;
$$;

-- =========================================================
-- 5. Claim an email send
-- =========================================================

create or replace function public.mcna_claim(
    p_url text,
    p_retry boolean default false
)
returns jsonb
language plpgsql
set search_path = pg_catalog, public
as $$
declare
    v public.mcna_leads;
begin
    update public.mcna_leads
    set
        email_status = 'sending',
        updated_at = now()
    where url = p_url
      and (
        email_status = 'pending'
        or (p_retry is true and email_status = 'failed')
      )
    returning * into v;

    if not found then
        return null;
    end if;

    insert into public.mcna_activities (
        lead_id, kind, detail
    )
    values (
        v.id, 'send_started', 'Email sending claimed by worker'
    );

    return to_jsonb(v);
end;
$$;

-- =========================================================
-- 6. Finish an email send
-- =========================================================

create or replace function public.mcna_finish(
    p_url text,
    p_status text
)
returns boolean
language plpgsql
set search_path = pg_catalog, public
as $$
declare
    v_id bigint;
begin
    if p_status is null
       or p_status not in ('sent', 'failed', 'uncertain') then
        raise exception 'Invalid delivery status';
    end if;

    update public.mcna_leads
    set
        email_status = p_status,
        updated_at = now(),
        sent_at = case
            when p_status = 'sent' then now()
            else sent_at
        end
    where url = p_url
      and email_status = 'sending'
    returning id into v_id;

    if not found then
        return false;
    end if;

    insert into public.mcna_activities (
        lead_id, kind, detail
    )
    values (
        v_id,
        'email_' || p_status,
        'Email delivery status updated by worker'
    );

    return true;
end;
$$;


-- =========================================================
-- 7. Restrict RPC execution
-- =========================================================

revoke execute on function public.mcna_approve(jsonb)
    from public, anon, authenticated;

revoke execute on function public.mcna_get(text)
    from public, anon, authenticated;

revoke execute on function public.mcna_claim(text, boolean)
    from public, anon, authenticated;

revoke execute on function public.mcna_finish(text, text)
    from public, anon, authenticated;

grant execute on function public.mcna_approve(jsonb)
    to service_role;

grant execute on function public.mcna_get(text)
    to service_role;

grant execute on function public.mcna_claim(text, boolean)
    to service_role;

grant execute on function public.mcna_finish(text, text)
    to service_role;

-- =========================================================
-- 8. Grant identity sequence permissions
-- =========================================================

grant usage, select on sequence
    public.mcna_leads_id_seq,
    public.mcna_activities_id_seq
to service_role;

commit;
