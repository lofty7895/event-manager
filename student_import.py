import csv
import re
from io import BytesIO, StringIO
from pathlib import PurePath
from zipfile import ZipFile

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_ROWS = 5000
EMAIL = re.compile(r"[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+")


def parse_students(filename, content):
    extension = PurePath(filename).suffix.lower()
    if extension == ".csv":
        try:
            return _parse_rows(csv.reader(StringIO(content.decode("utf-8-sig"), newline=""), strict=True))
        except (UnicodeError, csv.Error) as exc:
            raise ValueError("Upload a valid UTF-8 CSV file.") from exc
    if extension == ".xlsx":
        return _parse_xlsx(content)
    if extension == ".xls":
        return _parse_xls(content)
    raise ValueError("Choose a CSV, XLSX, or XLS file.")


def _parse_xlsx(content):
    from openpyxl import load_workbook

    workbook = None
    try:
        with ZipFile(BytesIO(content)) as archive:
            if sum(entry.file_size for entry in archive.infolist()) > 40 * 1024 * 1024:
                raise ValueError("The expanded workbook is too large.")
        workbook = load_workbook(BytesIO(content), read_only=True, data_only=True, keep_links=False)
        sheet = workbook.worksheets[0]
        sheet.reset_dimensions()
        return _parse_rows(sheet.values)
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Could not read the XLSX workbook.") from exc
    finally:
        if workbook is not None:
            workbook.close()


def _parse_xls(content):
    import xlrd

    try:
        with xlrd.open_workbook(file_contents=content, on_demand=True) as workbook:
            sheet = workbook.sheet_by_index(0)
            return _parse_rows(sheet.row_values(index) for index in range(sheet.nrows))
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Could not read the XLS workbook.") from exc


def _parse_rows(rows):
    rows = iter(rows)
    labels = [" ".join(str(value).lower().replace("_", " ").split()) for value in next(rows, ())]
    names = [i for i, label in enumerate(labels) if label in {"name", "student name", "full name"}]
    emails = [i for i, label in enumerate(labels)
              if label in {"email", "email id", "email address", "student email"}]
    if len(names) != 1 or len(emails) != 1:
        raise ValueError("The first row must contain one name column and one email column.")

    name_index, email_index = names[0], emails[0]
    students = {}
    duplicates = 0
    for row_number, row in enumerate(rows, 2):
        if row_number > MAX_ROWS + 1:
            raise ValueError(f"Upload at most {MAX_ROWS:,} rows at a time.")
        if not any(value is not None and str(value).strip() for value in row):
            continue
        name = row[name_index] if name_index < len(row) else None
        email = row[email_index] if email_index < len(row) else None
        name = name.strip() if isinstance(name, str) else ""
        email = email.strip().lower() if isinstance(email, str) else ""
        if not name or len(name) > 200 or "\x00" in name:
            raise ValueError(f"Row {row_number}: enter a student name of up to 200 characters.")
        if len(email) > 254 or "\x00" in email or not EMAIL.fullmatch(email):
            raise ValueError(f"Row {row_number}: enter a valid student email address.")
        if email in students:
            duplicates += 1
        else:
            students[email] = {"name": name, "email_id": email}
    if not students:
        raise ValueError("The file has no student rows.")
    return students, duplicates
