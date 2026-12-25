from flask import Flask, jsonify, request
import csv
import os
import tempfile

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_FILE = os.path.join(BASE_DIR, "students.csv")
FIELDS = ["id", "first_name", "last_name", "age"]
POST_FIELDS = {"first_name", "last_name", "age"}
PUT_FIELDS = POST_FIELDS
PATCH_FIELDS = {"age"}


def ensure_csv():
    """Create the CSV file with a header if it does not exist."""
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            writer.writeheader()


def read_students():
    ensure_csv()
    with open(CSV_FILE, "r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def write_students(students):
    """Write atomically to avoid leaving a partially-written CSV file."""
    fd, temp_path = tempfile.mkstemp(
        prefix="students_", suffix=".csv", dir=BASE_DIR, text=True
    )
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(students)
        os.replace(temp_path, CSV_FILE)
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


def validate_payload(required_fields, allowed_fields):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, (jsonify({"error": "Request body must be a JSON object."}), 400)

    if not data:
        return None, (jsonify({"error": "Request body must not be empty."}), 400)

    unknown = set(data) - allowed_fields
    if unknown:
        return None, (
            jsonify({"error": "Unknown field(s): " + ", ".join(sorted(unknown))}),
            400,
        )

    missing = required_fields - set(data)
    if missing:
        return None, (
            jsonify({"error": "Missing required field(s): " + ", ".join(sorted(missing))}),
            400,
        )

    return data, None


def validate_student_values(data):
    for field in ("first_name", "last_name"):
        if not isinstance(data[field], str) or not data[field].strip():
            return f"'{field}' must be a non-empty string."

    age = data["age"]
    if isinstance(age, bool) or not isinstance(age, int) or age < 0:
        return "'age' must be a non-negative integer."

    return None


def next_student_id(students):
    return max((int(student["id"]) for student in students), default=0) + 1


@app.get("/students")
def get_students():
    students = read_students()

    student_id = request.args.get("id")
    last_name = request.args.get("last_name")

    if student_id is not None and last_name is not None:
        return jsonify({"error": "Use either 'id' or 'last_name', not both."}), 400

    if student_id is not None:
        try:
            requested_id = int(student_id)
        except ValueError:
            return jsonify({"error": "Student ID must be an integer."}), 400

        for student in students:
            if int(student["id"]) == requested_id:
                return jsonify(student), 200
        return jsonify({"error": f"Student with ID {requested_id} was not found."}), 404

    if last_name is not None:
        matches = [
            student for student in students
            if student["last_name"].casefold() == last_name.casefold()
        ]
        if not matches:
            return jsonify({"error": f"No students found with last name '{last_name}'."}), 404
        return jsonify(matches), 200

    return jsonify(students), 200


@app.post("/students")
def create_student():
    data, error = validate_payload(POST_FIELDS, POST_FIELDS)
    if error:
        return error

    validation_error = validate_student_values(data)
    if validation_error:
        return jsonify({"error": validation_error}), 400

    students = read_students()
    student = {
        "id": str(next_student_id(students)),
        "first_name": data["first_name"].strip(),
        "last_name": data["last_name"].strip(),
        "age": str(data["age"]),
    }
    students.append(student)
    write_students(students)
    return jsonify(student), 201


@app.put("/students/<int:student_id>")
def update_student(student_id):
    data, error = validate_payload(PUT_FIELDS, PUT_FIELDS)
    if error:
        return error

    validation_error = validate_student_values(data)
    if validation_error:
        return jsonify({"error": validation_error}), 400

    students = read_students()
    for student in students:
        if int(student["id"]) == student_id:
            student.update({
                "first_name": data["first_name"].strip(),
                "last_name": data["last_name"].strip(),
                "age": str(data["age"]),
            })
            write_students(students)
            return jsonify(student), 200

    return jsonify({"error": f"Student with ID {student_id} was not found."}), 404


@app.patch("/students/<int:student_id>")
def patch_student(student_id):
    data, error = validate_payload(PATCH_FIELDS, PATCH_FIELDS)
    if error:
        return error

    if isinstance(data["age"], bool) or not isinstance(data["age"], int) or data["age"] < 0:
        return jsonify({"error": "'age' must be a non-negative integer."}), 400

    students = read_students()
    for student in students:
        if int(student["id"]) == student_id:
            student["age"] = str(data["age"])
            write_students(students)
            return jsonify(student), 200

    return jsonify({"error": f"Student with ID {student_id} was not found."}), 404


@app.delete("/students/<int:student_id>")
def delete_student(student_id):
    students = read_students()
    remaining = [s for s in students if int(s["id"]) != student_id]

    if len(remaining) == len(students):
        return jsonify({"error": f"Student with ID {student_id} was not found."}), 404

    write_students(remaining)
    return jsonify({"message": f"Student with ID {student_id} was successfully deleted."}), 200


if __name__ == "__main__":
    ensure_csv()
    app.run(host="127.0.0.1", port=5000, debug=True)
