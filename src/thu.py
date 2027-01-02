"""Chạy thử quét trên nhánh, không ghi vào main."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kho, quet
kho.day = lambda *a, **k: True
sys.argv = ["quet.py", "", ""]
quet.main()
