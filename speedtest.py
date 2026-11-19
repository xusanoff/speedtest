"""
Консольный замер скорости скачивания.

Скрипт делает N последовательных запросов к указанному адресу,
полностью скачивает каждый ответ и печатает:
  - время каждого запроса,
  - среднее время запроса,
  - общий объём скачанных данных,
  - скорость скачивания в Мбит/с (и МБ/с для удобства).

Используется только стандартная библиотека Python — ничего ставить не нужно.
"""

import argparse
import sys
import time
import urllib.error
import urllib.request

CHUNK_SIZE = 64 * 1024  # читаем ответ кусками по 64 КБ, чтобы не держать всё в памяти


def download_once(url: str, timeout: float) -> tuple[int, float]:
    """Делает один запрос, скачивает ответ целиком.

    Возвращает (количество скачанных байт, затраченное время в секундах).
    """
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "speedtest-script/1.0",
            # просим не отдавать ответ из кэша, чтобы замер был честным
            "Cache-Control": "no-cache",
        },
    )

    start = time.perf_counter()
    total_bytes = 0
    with urllib.request.urlopen(request, timeout=timeout) as response:
        while True:
            chunk = response.read(CHUNK_SIZE)
            if not chunk:  # пустой кусок = ответ скачан полностью
                break
            total_bytes += len(chunk)
    elapsed = time.perf_counter() - start

    return total_bytes, elapsed


def format_size(num_bytes: int) -> str:
    """Переводит байты в удобный для чтения вид: Б, КБ, МБ, ГБ (по основанию 1024)."""
    size = float(num_bytes)
    for unit in ("Б", "КБ", "МБ"):
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} ГБ"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Замер скорости скачивания по N последовательным запросам."
    )
    parser.add_argument("url", help="адрес, к которому делать запросы (например, тяжёлая картинка)")
    parser.add_argument(
        "-n", "--requests", type=int, default=10,
        help="количество запросов (по умолчанию 10)",
    )
    parser.add_argument(
        "-t", "--timeout", type=float, default=30,
        help="таймаут одного запроса в секундах (по умолчанию 30)",
    )
    args = parser.parse_args()

    if not args.url.startswith(("http://", "https://")):
        parser.error("адрес должен начинаться с http:// или https://")
    if args.requests < 1:
        parser.error("количество запросов должно быть не меньше 1")

    return args


def main() -> int:
    args = parse_args()
    print(f"Адрес: {args.url}")
    print(f"Запросов: {args.requests} (последовательно)\n")

    total_bytes = 0
    total_time = 0.0

    for i in range(1, args.requests + 1):
        try:
            size, elapsed = download_once(args.url, args.timeout)
        except urllib.error.HTTPError as e:
            print(f"Ошибка: сервер ответил {e.code} {e.reason}", file=sys.stderr)
            return 1
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            print(f"Ошибка сети на запросе {i}: {e}", file=sys.stderr)
            return 1

        total_bytes += size
        total_time += elapsed
        print(f"  #{i:>2}: {format_size(size):>12} за {elapsed:.3f} с")

    avg_time = total_time / args.requests

    if total_time == 0:
        print("Слишком быстрый ответ, скорость посчитать нельзя.", file=sys.stderr)
        return 1

    # Скорость = всего скачано / всего времени на скачивание.
    bytes_per_sec = total_bytes / total_time
    mbit_per_sec = bytes_per_sec * 8 / 1_000_000   # мегабиты в секунду (как у провайдеров)
    mbyte_per_sec = bytes_per_sec / (1024 * 1024)  # мегабайты в секунду (как в браузере)

    print("\nРезультат:")
    print(f"  Среднее время запроса: {avg_time:.3f} с")
    print(f"  Всего скачано:         {format_size(total_bytes)} ({total_bytes} байт)")
    print(f"  Скорость скачивания:   {mbit_per_sec:.2f} Мбит/с ({mbyte_per_sec:.2f} МБ/с)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
