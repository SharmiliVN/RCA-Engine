import glob
import os
import re
from datetime import datetime

import pandas as pd


def _col_letter_to_index(col: str) -> int:
    col = col.strip().upper()
    value = 0
    for char in col:
        if not ("A" <= char <= "Z"):
            raise ValueError(f"Invalid column letter: {col}")
        value = value * 26 + (ord(char) - ord("A") + 1)
    return value - 1


def _cell_to_row_col(cell_ref: str) -> tuple[int, int]:
    match = re.fullmatch(r"([A-Za-z]+)(\d+)", str(cell_ref).strip())
    if not match:
        raise ValueError(f"Invalid cell reference: {cell_ref}")
    col_ref, row_ref = match.group(1), match.group(2)
    return int(row_ref) - 1, _col_letter_to_index(col_ref)


def _normalize_headers(values: list) -> list:
    headers = []
    for idx, value in enumerate(values):
        candidate = str(value).strip() if value is not None and str(value).strip() else f"col_{idx + 1}"
        headers.append(candidate)
    return headers


def _is_blank_value(value) -> bool:
    return value is None or (isinstance(value, float) and pd.isna(value)) or str(value).strip() == ""


def _row_is_fully_blank(series: pd.Series) -> bool:
    return all(_is_blank_value(v) for v in series.tolist())


def _resolve_workfile_path(working_file_cfg: dict, target_date: str) -> tuple[str | None, list[str], str | None]:
    folder_path = working_file_cfg.get("folder_path", "config/workfiles")
    file_pattern = working_file_cfg.get("file_pattern")
    date_format = working_file_cfg.get("date_format_in_name", "%d-%b-%y")
    pick_strategy = working_file_cfg.get("pick_strategy", "latest_modified")

    if not file_pattern:
        return None, [], "Missing 'file_pattern' in rca.working_file config"

    date_token = datetime.strptime(target_date, "%Y-%m-%d").strftime(date_format)
    resolved_pattern = file_pattern.format(date=date_token)
    glob_pattern = os.path.join(folder_path, resolved_pattern)

    matches = glob.glob(glob_pattern)
    if not matches:
        return None, [], f"No files matched pattern: {glob_pattern}"

    if pick_strategy == "latest_modified":
        selected = max(matches, key=os.path.getmtime)
    elif pick_strategy == "largest_size":
        selected = max(matches, key=os.path.getsize)
    else:
        selected = matches[0]

    return selected, sorted(matches), None


def _table_from_sheet(df_sheet_raw: pd.DataFrame, table_cfg: dict) -> dict:
    table_name = table_cfg.get("table_name", "table")
    start_cell = table_cfg.get("start_cell")
    end_cell = table_cfg.get("end_cell")
    has_header = table_cfg.get("has_header", True)
    max_rows = int(table_cfg.get("max_rows", 2000))
    required_columns = table_cfg.get("required_columns", []) or []
    end_condition = table_cfg.get("end_condition", {}) or {}

    if not start_cell:
        return {
            "table_name": table_name,
            "status": "FAIL",
            "error": "Missing start_cell"
        }

    start_row_idx, start_col_idx = _cell_to_row_col(start_cell)

    if end_cell:
        end_row_idx, end_col_idx = _cell_to_row_col(end_cell)
        extracted = df_sheet_raw.iloc[start_row_idx:end_row_idx + 1, start_col_idx:end_col_idx + 1].copy()
    else:
        extracted = df_sheet_raw.iloc[start_row_idx:start_row_idx + max_rows, start_col_idx:].copy()
        extracted = extracted.dropna(axis=1, how="all")

    if extracted.empty:
        return {
            "table_name": table_name,
            "status": "FAIL",
            "error": "No data extracted for configured range"
        }

    if has_header:
        header_values = extracted.iloc[0].tolist()
        headers = _normalize_headers(header_values)
        data_rows = extracted.iloc[1:].copy()
        data_rows.columns = headers
    else:
        headers = [f"col_{i+1}" for i in range(len(extracted.columns))]
        data_rows = extracted.copy()
        data_rows.columns = headers

    stop_type = str(end_condition.get("type", "")).strip().lower()
    sentinel_text = str(end_condition.get("sentinel_text", "")).strip().lower()
    key_column = end_condition.get("key_column")

    bounded_records = []
    for _, row in data_rows.iterrows():
        if stop_type == "blank_row" and _row_is_fully_blank(row):
            break

        if stop_type == "key_column_blank" and key_column:
            if isinstance(key_column, str) and re.fullmatch(r"[A-Za-z]+", key_column.strip()):
                key_col_idx_abs = _col_letter_to_index(key_column)
                key_col_idx_rel = key_col_idx_abs - start_col_idx
                key_col_name = headers[key_col_idx_rel] if 0 <= key_col_idx_rel < len(headers) else None
            else:
                key_col_name = str(key_column)

            if key_col_name and key_col_name in row and _is_blank_value(row.get(key_col_name)):
                break

        if stop_type == "sentinel_text" and sentinel_text:
            row_values_joined = " | ".join(str(v).strip().lower() for v in row.tolist() if not _is_blank_value(v))
            if sentinel_text in row_values_joined:
                break

        if _row_is_fully_blank(row):
            continue

        bounded_records.append({k: (None if _is_blank_value(v) else v) for k, v in row.to_dict().items()})

    missing_columns = [col for col in required_columns if col not in headers]
    status = "PASS" if not missing_columns else "WARN"

    return {
        "table_name": table_name,
        "status": status,
        "start_cell": start_cell,
        "end_cell": end_cell,
        "columns": headers,
        "row_count": len(bounded_records),
        "missing_required_columns": missing_columns,
        "data": bounded_records
    }


def read_excel_workfile(workfile_config, target_date: str = None):
    try:
        if isinstance(workfile_config, str):
            df = pd.read_excel(workfile_config)
            return {
                "status": "PASS",
                "file_path": workfile_config,
                "mode": "legacy",
                "data": df.to_dict(orient="records")
            }

        working_file_cfg = workfile_config or {}
        if not target_date:
            return {"status": "FAIL", "error": "target_date is required for working_file config"}

        file_path, matched_files, file_error = _resolve_workfile_path(working_file_cfg, target_date)
        if file_error:
            return {
                "status": "FAIL",
                "error": file_error,
                "matched_files": matched_files
            }

        sheets_cfg = working_file_cfg.get("sheets", [])
        if not sheets_cfg:
            df = pd.read_excel(file_path)
            return {
                "status": "PASS",
                "file_path": file_path,
                "matched_files": matched_files,
                "mode": "no_sheet_config",
                "data": df.to_dict(orient="records")
            }

        workbook = pd.ExcelFile(file_path)
        parsed_sheets = {}
        sheet_errors = []

        for sheet_cfg in sheets_cfg:
            sheet_name = sheet_cfg.get("name")
            if not sheet_name:
                sheet_errors.append("Missing sheet name in config")
                continue

            if sheet_name not in workbook.sheet_names:
                parsed_sheets[sheet_name] = {
                    "status": "FAIL",
                    "error": f"Sheet '{sheet_name}' not found",
                    "tables": []
                }
                continue

            df_sheet_raw = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
            table_cfgs = sheet_cfg.get("tables", [])
            table_results = []

            for table_cfg in table_cfgs:
                table_results.append(_table_from_sheet(df_sheet_raw, table_cfg))

            parsed_sheets[sheet_name] = {
                "status": "PASS",
                "tables": table_results
            }

        return {
            "status": "PASS",
            "file_path": file_path,
            "matched_files": matched_files,
            "available_sheets": workbook.sheet_names,
            "sheets": parsed_sheets,
            "errors": sheet_errors
        }
    except Exception as e:
        return {"status": "FAIL", "error": str(e)}


def extract_table_data(excel_result: dict) -> dict:
    """
    Normalize read_excel_workfile output into flat table dictionary:
      {table_name: [row_dict, ...], ...}

    Supports:
    - structured mode: {sheets: {sheet: {tables: [{table_name, data}, ...]}}}
    - legacy mode: {data: [...]} -> {default: [...]} 
    """
    if not isinstance(excel_result, dict):
        return {}

    table_data = {}

    sheets = excel_result.get("sheets")
    if isinstance(sheets, dict):
        for _, sheet_payload in sheets.items():
            if not isinstance(sheet_payload, dict):
                continue
            for table in sheet_payload.get("tables", []) or []:
                if not isinstance(table, dict):
                    continue
                table_name = table.get("table_name")
                rows = table.get("data", [])
                if table_name and isinstance(rows, list):
                    table_data[table_name] = rows
        return table_data

    legacy_rows = excel_result.get("data")
    if isinstance(legacy_rows, list):
        table_data["default"] = legacy_rows

    return table_data