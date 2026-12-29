-- Your export already says agent or person. Keep saving it on every request.
-- ASK THE OWNER: your real table and column names. The ones below are examples (Postgres).

-- every Monday: agents that called before and not in the last 14 days
select account_id, max(at)::date as last_call, count(*) as calls_before
from api_events
where via = 'agent' and at > now() - interval '60 days'
group by 1
having max(at) < now() - interval '14 days'
order by calls_before desc;

-- the file for: software.py usage events.csv
select account_id as account, at::date as date, via, action as feature, status_code as status, count(*) as calls
from api_events
where at > now() - interval '120 days'
group by 1, 2, 3, 4, 5;
