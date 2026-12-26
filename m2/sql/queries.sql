-- CyberShield / Membre 2
-- La vue temporaire firewall_logs est créée par src/analysis.py.

-- 1. Nombre et pourcentage d'événements par décision du firewall
SELECT action, COUNT(*) AS total_events,
       ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM firewall_logs), 2) AS percentage
FROM firewall_logs
GROUP BY action
ORDER BY total_events DESC;

-- 2. Les dix ports de destination les plus fréquents
SELECT destination_port, COUNT(*) AS total_events
FROM firewall_logs
GROUP BY destination_port
ORDER BY total_events DESC
LIMIT 10;

-- 3. Volume de trafic par décision du firewall
SELECT action, SUM(bytes) AS total_bytes, AVG(bytes) AS average_bytes
FROM firewall_logs
GROUP BY action
ORDER BY total_bytes DESC;

-- 4. Volumes envoyés/reçus par port de destination
SELECT destination_port,
       SUM(bytes_sent) AS total_bytes_sent,
       SUM(bytes_received) AS total_bytes_received,
       SUM(bytes_sent + bytes_received) AS total_traffic
FROM firewall_logs
GROUP BY destination_port
ORDER BY total_traffic DESC
LIMIT 10;

-- 5. Nombre de paquets par décision du firewall
SELECT action, SUM(packets) AS total_packets,
       AVG(packets) AS average_packets
FROM firewall_logs
GROUP BY action
ORDER BY total_packets DESC;
