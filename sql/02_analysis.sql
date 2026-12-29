SELECT q.queue_name, COUNT(*) AS Offered, COUNT(c.agent_id) AS Answered,
 SUM(CASE WHEN c.status='abandoned' THEN 1 ELSE 0 END) AS Abandoned,
 SUM(CASE WHEN c.wait_seconds>q.sla_seconds THEN 1 ELSE 0 END) AS Late,
 AVG(CASE WHEN c.wait_seconds<=q.sla_seconds THEN 1.0 ELSE 0 END) AS Target,
 AVG(c.wait_seconds) AS ASA, AVG(c.handle_seconds) AS AHT,
 AVG(c.resolved_first_contact) AS FCR,
 AVG(CASE WHEN c.status='abandoned' THEN 1.0 ELSE 0 END) AS `Abandon rate`
FROM calls c JOIN queues q ON q.id=c.queue_id
GROUP BY q.queue_name ORDER BY q.queue_name;

WITH hourly AS (
 SELECT SUBSTR(CAST(started_at AS CHAR),1,13) AS arrival_hour,
 COUNT(*) AS offered, COUNT(agent_id) AS answered, AVG(wait_seconds) AS asa_seconds
 FROM calls GROUP BY SUBSTR(CAST(started_at AS CHAR),1,13)
)
SELECT *, DENSE_RANK() OVER (ORDER BY offered DESC) AS volume_rank
FROM hourly ORDER BY volume_rank,arrival_hour;

SELECT a.id,a.team,COUNT(c.id) AS handled,AVG(c.handle_seconds) AS aht,
 AVG(c.resolved_first_contact) AS fcr
FROM agents a LEFT JOIN calls c ON c.agent_id=a.id GROUP BY a.id,a.team ORDER BY handled DESC;

SELECT u.region,u.account_type,COUNT(*) AS offered,COUNT(DISTINCT u.id) AS callers,
 AVG(c.wait_seconds) AS asa_seconds
FROM calls c JOIN callers u ON c.caller_id=u.id GROUP BY u.region,u.account_type;
