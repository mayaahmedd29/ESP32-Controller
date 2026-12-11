#!/bin/sh
# Usage: tools/test_api.sh [base_url]   (default: the ESP32)  e.g. http://127.0.0.1:8080
B=${1:-http://192.168.4.1}
echo "--- status";      curl -i -s $B/api/status
echo; echo "--- LED on";  curl -i -s -X POST -H "Content-Type: application/json" -d '{"state":"on"}' $B/api/led
echo; echo "--- LED off"; curl -i -s -X POST -H "Content-Type: application/json" -d '{"state":"off"}' $B/api/led
echo; echo "--- bad body (400)";  curl -i -s -X POST -H "Content-Type: application/json" -d 'hello' $B/api/led
echo; echo "--- bad state (400)"; curl -i -s -X POST -H "Content-Type: application/json" -d '{"state":"dim"}' $B/api/led
echo; echo "--- 404";     curl -i -s $B/nothing-here
echo; echo "--- 404 wrong method"; curl -i -s -X POST $B/api/status
echo; echo "--- clients"; curl -i -s $B/api/clients
