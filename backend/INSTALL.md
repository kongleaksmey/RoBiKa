# RoBiKa Backend Requirements

To install all required Python dependencies smoothly for RoBiKa, you can use either **`uv`** (recommended for blazing-fast resolution) or standard **`pip`**.

### Option A: Using `uv` (Recommended)
```bash
cd backend
uv venv
.\.venv\Scripts\Activate.ps1    # On Windows PowerShell
uv pip install -r requirements.txt
```

### Option B: Using Standard `pip`
```bash
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1      # On Windows PowerShell
pip install --upgrade pip
pip install -r requirements.txt
```
