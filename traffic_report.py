import json
import os
from collections import defaultdict

LOG_FILE = 'traffic_log.jsonl'

def bytes_to_human(b):
    if b < 1024:
        return f"{b} B"
    elif b < 1024**2:
        return f"{b/1024:.2f} KB"
    elif b < 1024**3:
        return f"{b/1024**2:.2f} MB"
    else:
        return f"{b/1024**3:.2f} GB"

def analyze():
    if not os.path.exists(LOG_FILE):
        print("Лог файл олдсонгүй. Эхлээд middleware ажиллуулаарай.")
        return

    logs = []
    with open(LOG_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    logs.append(json.loads(line))
                except:
                    pass

    if not logs:
        print("Лог хоосон байна.")
        return

    print("=" * 55)
    print("  ТРАФФИКИЙН ТАЙЛАН")
    print("=" * 55)

    total_requests = len(logs)
    total_bytes = sum(l['total_bytes'] for l in logs)
    total_response_bytes = sum(l['response_bytes'] for l in logs)
    avg_duration = sum(l['duration_ms'] for l in logs) / total_requests
    max_duration = max(l['duration_ms'] for l in logs)
    max_path = max(logs, key=lambda l: l['duration_ms'])['path']

    print(f"\n📊 НИЙТ СТАТИСТИК ({total_requests} хүсэлт)")
    print(f"  Нийт дамжсан өгөгдөл : {bytes_to_human(total_bytes)}")
    print(f"  Нийт хариу өгөгдөл   : {bytes_to_human(total_response_bytes)}")
    print(f"  Дундаж хугацаа       : {avg_duration:.1f} ms")
    print(f"  Хамгийн удаан        : {max_duration:.1f} ms ({max_path})")

    print(f"\n📍 URL-ЭЭР АНГИЛСАН ХЭРЭГЛЭЭ")
    url_stats = defaultdict(lambda: {'count': 0, 'bytes': 0, 'duration': 0})
    for l in logs:
        url_stats[l['path']]['count'] += 1
        url_stats[l['path']]['bytes'] += l['total_bytes']
        url_stats[l['path']]['duration'] += l['duration_ms']

    for path, stats in sorted(url_stats.items(), key=lambda x: x[1]['bytes'], reverse=True):
        avg_dur = stats['duration'] / stats['count']
        print(f"  {path}")
        print(f"    {stats['count']} хүсэлт | {bytes_to_human(stats['bytes'])} | дундаж {avg_dur:.0f}ms")

    avg_bytes_per_request = total_bytes / total_requests
    print(f"\n📱 НЭГ ХҮСЭЛТИЙН ДУНДАЖ: {bytes_to_human(avg_bytes_per_request)}")

    print(f"\n📈 ХЭРЭГЛЭГЧИЙН ТООНООР ПРОЕКЦ (сард, өдөрт 10 хүсэлт)")
    print(f"  {'Хэрэглэгч':<12} {'Өдөрт':<15} {'Сард':<15} {'Vercel'}")
    print(f"  {'-'*58}")
    for users in [10, 50, 100, 500, 1000]:
        daily = avg_bytes_per_request * 10 * users
        monthly = daily * 30
        if monthly < 100 * 1024**3:
            tier = "✓ Үнэгүй (100GB)"
        elif monthly < 1024**4:
            tier = "⚠ Pro ($20/сар)"
        else:
            tier = "✗ Тусгай сервер"
        print(f"  {users:<12} {bytes_to_human(daily):<15} {bytes_to_human(monthly):<15} {tier}")

    print(f"\n💡 ЗӨВЛӨМЖ")
    monthly_100 = avg_bytes_per_request * 10 * 100 * 30
    if monthly_100 < 100 * 1024**3:
        print(f"  ✓ Vercel үнэгүй tier 100 хэрэглэгчид хангалттай")
    else:
        print(f"  ⚠ Vercel Pro авах хэрэгтэй")

    if max_duration > 10000:
        print(f"  ⚠ {max_path} endpoint 10с хэтэрсэн → Vercel Pro шаардлагатай")
    else:
        print(f"  ✓ Бүх endpoint 10с-ын хязгаарт багтаж байна")

    print("=" * 55)

if __name__ == '__main__':
    analyze()
