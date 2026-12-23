# -*- coding: utf-8 -*-
"""Excel 导入导出：学生、教师、三级指标。"""
from __future__ import annotations

from io import BytesIO

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HEAD_FILL = PatternFill("solid", fgColor="1F6FEB")
HEAD_FONT = Font(color="FFFFFF", bold=True)


def _style_header(ws, headers: list[str]) -> None:
    ws.append(headers)
    for idx, _ in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=idx)
        cell.fill = HEAD_FILL
        cell.font = HEAD_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[get_column_letter(idx)].width = max(14, len(headers[idx - 1]) * 2 + 4)
    ws.freeze_panes = "A2"


def _to_bytes(wb: Workbook) -> BytesIO:
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


def student_template() -> BytesIO:
    wb = Workbook()
    ws = wb.active
    ws.title = "学生导入"
    _style_header(ws, ["学号", "姓名", "性别", "年级", "班级", "入学日期(YYYY-MM-DD)", "备注"])
    ws.append(["2026001", "张三", "男", "一年级", "一年级1班", "2026-09-01", "示例行，可删除"])
    ws2 = wb.create_sheet("填写说明")
    for line in [
        "1. 学号必填且全校唯一；姓名必填。",
        "2. 性别填写：男 / 女。",
        "3. 年级、班级必须与系统中已存在的名称完全一致。",
        "4. 入学日期格式 YYYY-MM-DD，可留空。",
        "5. 请勿修改表头顺序，示例行请删除后再导入。",
    ]:
        ws2.append([line])
    ws2.column_dimensions["A"].width = 80
    return _to_bytes(wb)


def export_rows(headers: list[str], rows: list[list], sheet_name: str = "数据") -> BytesIO:
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name[:30]
    _style_header(ws, headers)
    for r in rows:
        ws.append(r)
    return _to_bytes(wb)


def read_sheet(content: bytes, max_rows: int = 2000) -> list[list]:
    wb = load_workbook(BytesIO(content), read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]
    rows = []
    for i, row in enumerate(ws.iter_rows(values_only=True)):
        if i == 0:
            continue
        if all(v is None or str(v).strip() == "" for v in row):
            continue
        rows.append(["" if v is None else str(v).strip() for v in row])
        if len(rows) >= max_rows:
            break
    wb.close()
    return rows


def indicator_template() -> BytesIO:
    wb = Workbook()
    ws = wb.active
    ws.title = "指标导入"
    _style_header(ws, ["一级指标", "二级指标", "三级指标", "点评类型", "默认红花数", "行为描述"])
    ws.append(["德", "文明礼仪", "主动问好", "表扬", "1", "见到老师同学主动问好"])
    ws.append(["德", "文明礼仪", "遵守纪律", "待改进", "0", "课堂纪律需要改进"])
    ws2 = wb.create_sheet("填写说明")
    for line in [
        "1. 一级、二级、三级指标名称均必填，同一父级下不允许重名。",
        "2. 点评类型只填「表扬」或「待改进」；待改进默认红花数为 0。",
        "3. 默认红花数为 1-10 的整数，留空按 1 处理。",
        "4. 行为描述可留空，建议不超过 50 字。",
        "5. 示例行请删除后再导入。",
    ]:
        ws2.append([line])
    ws2.column_dimensions["A"].width = 80
    return _to_bytes(wb)


def teacher_template() -> BytesIO:
    wb = Workbook()
    ws = wb.active
    ws.title = "教师导入"
    _style_header(ws, ["登录账号", "姓名", "手机号", "角色", "部门", "任教班级(用逗号分隔)"])
    ws.append(["t1001", "李老师", "13800000000", "普通教师", "语文组", "一年级1班"])
    ws2 = wb.create_sheet("填写说明")
    for line in [
        "1. 登录账号必填且唯一，建议使用工号。",
        "2. 角色可填：学校管理员 / 年级管理员 / 普通教师。",
        "3. 任教班级需与系统班级名称完全一致，多个用英文逗号分隔。",
        "4. 初始密码统一为 Cq@123456，首次登录后需修改。",
    ]:
        ws2.append([line])
    ws2.column_dimensions["A"].width = 80
    return _to_bytes(wb)
