#!/usr/bin/env bash
# Dijalankan service "setup". Aman diulang.
set -eu

es() {
  curl -fsS -u "elastic:${ELASTIC_PASSWORD}" -H 'Content-Type: application/json' \
    -X "$1" "http://elasticsearch:9200$2" -d "$3"
  echo
}

es POST /_security/user/kibana_system/_password "{\"password\":\"${KIBANA_PASSWORD}\"}"
es PUT /_security/role/logstash_writer \
  '{"cluster":["monitor"],"indices":[{"names":["nginx-logs-*","app-logs-*"],"privileges":["auto_configure","create_index","write"]}]}'
es PUT /_security/user/logstash_writer \
  "{\"password\":\"${LOGSTASH_WRITER_PASSWORD}\",\"roles\":[\"logstash_writer\"]}"
# single node: tanpa replica supaya index hijau
es PUT /_index_template/lapak-logs \
  '{"index_patterns":["nginx-logs-*","app-logs-*"],"priority":200,"template":{"settings":{"number_of_replicas":0}}}'
