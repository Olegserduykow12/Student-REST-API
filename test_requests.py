import json
from pathlib import Path
import requests

BASE_URL = "http://127.0.0.1:5000"
RESULTS_FILE = Path(__file__).with_name("results.txt")
lines = []


def log(title, response):
    """Print and collect each HTTP response for results.txt."""
    try:
        body = json.dumps(response.json(), ensure_ascii=False, indent=2)
    except ValueError:
        body = response.text

    output = (
        f"{title}\n"
        f"HTTP {response.status_code}\n"
        f"{body}\n"
        f"{'-' * 60}"
    )
    print(output)
    lines.append(output)


def send(method, path, title, **kwargs):
    try:
        response = requests.request(
            method, f"{BASE_URL}{path}", timeout=5, **kwargs
        )
    except requests.RequestException as exc:
        message = (
            f"{title}\nERROR: {exc}\n"
            "Make sure the Flask server is running: python app.py\n"
            f"{'-' * 60}"
        )
        print(message)
        lines.append(message)
        raise SystemExit(1)
    log(title, response)
    response.raise_for_status()
    return response


def main():
    # 1. Get all existing students.
    send("GET", "/students", "1. GET — all existing students")

    # 2. Create three students.
    created = []
    sample_students = [
        {"first_name": "Anna", "last_name": "Shevchenko", "age": 20},
        {"first_name": "Ivan", "last_name": "Petrenko", "age": 21},
        {"first_name": "Olena", "last_name": "Kovalenko", "age": 22},
    ]
    for number, student_data in enumerate(sample_students, start=1):
        response = send(
            "POST", "/students", f"2.{number}. POST — create student",
            json=student_data
        )
        created.append(response.json())

    # 3. Get all students.
    send("GET", "/students", "3. GET — all students after creation")

    # 4. Update the age of the second created student.
    second_id = created[1]["id"]
    send(
        "PATCH", f"/students/{second_id}", "4. PATCH — update second student's age",
        json={"age": 25}
    )

    # 5. Get the second student.
    send(
        "GET", f"/students?id={second_id}",
        "5. GET — second student"
    )

    # 6. Replace all editable fields of the third student.
    third_id = created[2]["id"]
    send(
        "PUT", f"/students/{third_id}", "6. PUT — update third student",
        json={"first_name": "Olha", "last_name": "Bondarenko", "age": 23}
    )

    # 7. Get the third student.
    send(
        "GET", f"/students?id={third_id}",
        "7. GET — third student"
    )

    # 8. Get all students.
    send("GET", "/students", "8. GET — all students before deletion")

    # 9. Delete the first created student.
    first_id = created[0]["id"]
    send(
        "DELETE", f"/students/{first_id}", "9. DELETE — first created student"
    )

    # 10. Get all students after deletion.
    send("GET", "/students", "10. GET — all students after deletion")

    RESULTS_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nResults saved to: {RESULTS_FILE}")


if __name__ == "__main__":
    main()
