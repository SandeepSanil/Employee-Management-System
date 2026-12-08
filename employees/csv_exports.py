import csv

from django.http import StreamingHttpResponse


class Echo:
    def write(self, value):
        return value


def safe_spreadsheet_value(value):
    if not isinstance(value, str):
        return value

    formula_prefix = value.lstrip(' \t\r\n')[:1]
    if formula_prefix in ('=', '+', '-', '@') or value.startswith(('\t', '\r')):
        return "'" + value
    return value


def csv_response(filename, headers, rows):
    writer = csv.writer(Echo())

    def generate_rows():
        yield writer.writerow(headers)
        for row in rows:
            yield writer.writerow(
                [safe_spreadsheet_value(value) for value in row],
            )

    response = StreamingHttpResponse(
        generate_rows(),
        content_type='text/csv; charset=utf-8',
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
