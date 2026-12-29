# Python operations examples

Two small tools for checking the health of a service and importing its state changes. Both run with Python 3.10+ and the standard library. All examples use synthetic data.

## [Service health](service-health/health.py)

An automated check should distinguish a service failure from broken monitoring data. This command reads one JSON object per line, counts HTTP 5xx responses by service and discards other fields. Exit status 0 means no server errors, 1 means a server error occurred and 2 means empty or malformed input. Input errors take precedence.

From the repository root in Bash:

~~~bash
printf '%s\n' '{"service":"api","status":200}' '{"service":"api","status":503}' | python3 service-health/health.py
echo $?  # 1
python3 -m unittest discover -s service-health -v
~~~

Memory grows with the number of service names and the largest line. Use a controlled set of service names. The tool summarizes one batch and does not calculate uptime.

## [Replay-safe event import](event-import/importer.py)

A scheduler may retry an import after losing its connection. A stable event ID makes a second run safe. Identical rows are skipped. A conflicting ID or invalid state rolls back the entire batch, including rows already processed.

~~~bash
printf 'event_id,service,state\n1,api,up\n2,worker,down\n' > events.csv
python3 event-import/importer.py demo.db < events.csv  # inserts 2
python3 event-import/importer.py demo.db < events.csv  # inserts 0
python3 -m unittest discover -s event-import -v
~~~

SQLite holds a write lock during the import. This favors correctness for small local batches over concurrent write throughput. A correction needs a new event ID. Tests use temporary databases.

## Development

These examples were developed with AI assistance. They demonstrate engineering choices and failure handling using synthetic inputs.
The health monitor accepts api, worker and web by default. Set HEALTH_SERVICES to a comma-separated list to replace those names. Unknown services count as invalid input.
