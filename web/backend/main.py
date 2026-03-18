"""
Excel Merger Pro - Web Backend (FastAPI)
Reuses domain/service logic from the desktop app.
PYTHONPATH=/app is set, src/ is copied into the container.
"""
import os

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import tempfile, json, shutil
from typing import List, Optional

import logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

app = FastAPI(title="Excel Merger Pro API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── helpers ──────────────────────────────────────────────────────────────────

def _save_upload(upload: UploadFile, dest: str):
    with open(dest, "wb") as f:
        shutil.copyfileobj(upload.file, f)


# ── endpoints ────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/sheets")
async def get_sheets(file: UploadFile = File(...)):
    """Return sheet names for an uploaded Excel file."""
    from src.infrastructure.excel_reader import PandasSheetReader
    from src.domain.value_objects import FilePath

    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
        _save_upload(file, tmp.name)
        tmp_path = tmp.name

    try:
        reader = PandasSheetReader()
        sheets = reader.get_sheet_names(FilePath(tmp_path))
        return {"sheets": [s.value for s in sheets]}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        os.unlink(tmp_path)


@app.post("/api/columns")
async def get_columns(
    file: UploadFile = File(...),
    sheet: str = Form(...),
):
    """Return column names for a specific sheet."""
    from src.infrastructure.excel_reader import PandasSheetReader
    from src.domain.value_objects import FilePath, SheetName

    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
        _save_upload(file, tmp.name)
        tmp_path = tmp.name

    try:
        reader = PandasSheetReader()
        df = reader.read_sheet(FilePath(tmp_path), SheetName(sheet))
        return {"columns": list(df.columns)}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        os.unlink(tmp_path)


@app.post("/api/merge")
async def merge_files(
    files: List[UploadFile] = File(...),
    sheets: str = Form(...),          # JSON: {"filename": ["Sheet1", ...]}
    options: str = Form("{}"),        # JSON: ProcessingOptions-like dict
):
    """Merge multiple Excel files and return the result."""
    import pandas as pd
    from src.infrastructure.excel_reader import PandasSheetReader
    from src.domain.value_objects import FilePath, SheetName
    from src.domain.entities import SourceFile

    sheets_map: dict = json.loads(sheets)
    tmp_files = []

    try:
        reader = PandasSheetReader()
        source_files = []

        for upload in files:
            with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
                _save_upload(upload, tmp.name)
                tmp_files.append(tmp.name)

            path = FilePath(tmp.name)
            all_sheets = reader.get_sheet_names(path)
            sf = SourceFile(path, all_sheets)

            selected_names = sheets_map.get(upload.filename, [])
            if selected_names:
                # match by value
                for sheet_obj in all_sheets:
                    if sheet_obj.value in selected_names:
                        sf.select_sheet(sheet_obj)
            else:
                sf.select_all_sheets()
            source_files.append(sf)

        # Simple merge: concat all selected sheets
        dfs = []
        for sf in source_files:
            for sheet in sf.selected_sheets:
                df = reader.read_sheet(sf.path, sheet)
                dfs.append(df)

        if not dfs:
            raise HTTPException(status_code=400, detail="No data to merge")

        result = pd.concat(dfs, ignore_index=True)

        out = tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False)
        out.close()
        result.to_excel(out.name, index=False)

        return FileResponse(
            out.name,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename="merged_result.xlsx",
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Merge error")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        for f in tmp_files:
            try: os.unlink(f)
            except: pass


@app.post("/api/vlookup")
async def vlookup(
    main_file: UploadFile = File(...),
    main_sheet: str = Form(...),
    lookup_file: UploadFile = File(...),
    lookup_sheet: str = Form(...),
    lookup_key_columns: str = Form(...),        # JSON array
    lookup_table_key_columns: str = Form(...),  # JSON array
    return_columns: str = Form(...),            # JSON array
    not_found_value: Optional[str] = Form(None),
):
    """Perform VLOOKUP between two Excel files."""
    from src.infrastructure.excel_reader import PandasSheetReader
    from src.application.services.lookup_service import LookupService
    from src.domain.processing_options import LookupConfig
    from src.domain.value_objects import FilePath, SheetName

    tmp_main = tmp_lookup = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as t:
            _save_upload(main_file, t.name)
            tmp_main = t.name

        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as t:
            _save_upload(lookup_file, t.name)
            tmp_lookup = t.name

        reader = PandasSheetReader()
        main_df = reader.read_sheet(FilePath(tmp_main), SheetName(main_sheet))
        lookup_df = reader.read_sheet(FilePath(tmp_lookup), SheetName(lookup_sheet))

        config = LookupConfig(
            lookup_key_columns=tuple(json.loads(lookup_key_columns)),
            lookup_table_key_columns=tuple(json.loads(lookup_table_key_columns)),
            return_columns=tuple(json.loads(return_columns)),
            not_found_value=not_found_value,
        )

        svc = LookupService()
        result_df = svc.lookup(main_df, lookup_df, config)

        total = len(result_df)
        first_ret = config.return_columns[0]
        found = int(result_df[first_ret].notna().sum()) if first_ret in result_df.columns else 0

        out = tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False)
        out.close()
        result_df.to_excel(out.name, index=False)

        return FileResponse(
            out.name,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename="vlookup_result.xlsx",
            headers={"X-Stats": f"{found}/{total} rows matched"},
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        for f in [tmp_main, tmp_lookup]:
            if f:
                try: os.unlink(f)
                except: pass
