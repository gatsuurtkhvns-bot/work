import time
import json
import os
from datetime import datetime

LOG_FILE = 'traffic_log.jsonl'  # JSON Lines формат - илүү найдвартай

class TrafficMonitorMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start_time = time.time()
        request_size = len(request.body) if request.body else 0

        response = self.get_response(request)

        response_size = len(response.content) if hasattr(response, 'content') else 0
        duration_ms = round((time.time() - start_time) * 1000, 2)

        log_entry = {
            'time': datetime.now().isoformat(),
            'method': request.method,
            'path': request.path,
            'status': response.status_code,
            'duration_ms': duration_ms,
            'request_bytes': request_size,
            'response_bytes': response_size,
            'total_bytes': request_size + response_size,
        }

        # JSON Lines - мөр бүр тусдаа JSON, эвдрэхгүй
        try:
            with open(LOG_FILE, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry) + '\n')
        except Exception as e:
            pass

        return response
