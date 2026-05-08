"""图表和数据导出工具"""

from __future__ import annotations

import io
from typing import Optional

import pandas as pd
import plotly.graph_objects as go


class ChartExporter:
    """将 Plotly 图表导出为图片或 HTML，DataFrame 导出为 CSV"""

    @staticmethod
    def to_png_bytes(fig: go.Figure, width: int = 1200, height: int = 600) -> bytes:
        """导出为 PNG 字节数据"""
        return fig.to_image(format="png", width=width, height=height, engine="kaleido")

    @staticmethod
    def to_svg_bytes(fig: go.Figure, width: int = 1200, height: int = 600) -> bytes:
        """导出为 SVG 字节数据"""
        return fig.to_image(format="svg", width=width, height=height, engine="kaleido")

    @staticmethod
    def to_html_bytes(fig: go.Figure) -> bytes:
        """导出为交互式 HTML 字节数据"""
        html = fig.to_html(include_plotlyjs="cdn", full_html=True)
        return html.encode("utf-8")

    @staticmethod
    def df_to_csv_bytes(df: pd.DataFrame) -> bytes:
        """DataFrame 导出为 CSV 字节数据（UTF-8 BOM 以便 Excel 正确识别中文）"""
        buf = io.BytesIO()
        buf.write(b"\xef\xbb\xbf")  # UTF-8 BOM
        df.to_csv(buf, index=False)
        return buf.getvalue()

    @staticmethod
    def df_to_json_bytes(df: pd.DataFrame) -> bytes:
        """DataFrame 导出为 JSON 字节数据"""
        return df.to_json(orient="records", force_ascii=False, indent=2).encode("utf-8")
