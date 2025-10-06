---
description: Publish automix package to PyPI
---

# Publishing AutoMix to PyPI

## Prerequisites

1. **Install build dependencies**:
```bash
uv add --dev build twine
```

2. **Create PyPI accounts** (if not done already):
   - Test PyPI: https://test.pypi.org/account/register/
   - Production PyPI: https://pypi.org/account/register/

3. **Generate API tokens**:
   - Test PyPI: https://test.pypi.org/manage/account/token/
   - Production PyPI: https://pypi.org/manage/account/token/

## Step 1: Pre-publication Checks

1. **Run all tests**:
```bash
uv run pytest
```

2. **Check code quality**:
```bash
uv run ruff check .
uv run mypy src/
```

3. **Update version** in `pyproject.toml` if needed

4. **Verify package structure**:
```bash
find src/ -name "*.py" | head -10
```

## Step 2: Build the Package

1. **Clean previous builds**:
```bash
rm -rf dist/ build/ *.egg-info/
```

2. **Build the package**:
```bash
uv run python -m build
```

3. **Verify build artifacts**:
```bash
ls -la dist/
```

## Step 3: Test on Test PyPI (Recommended)

1. **Upload to Test PyPI**:
```bash
uv run twine upload --repository testpypi dist/*
```

2. **Test installation from Test PyPI**:
```bash
pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ automix
```

3. **Test the installed package**:
```bash
automix-plan --help
automix-render --help
```

## Step 4: Publish to Production PyPI

1. **Upload to PyPI**:
```bash
uv run twine upload dist/*
```

2. **Verify on PyPI**:
   - Visit: https://pypi.org/project/automix/

3. **Test installation**:
```bash
pip install automix
```

## Step 5: Post-Publication

1. **Tag the release**:
```bash
git tag v0.1.0
git push origin v0.1.0
```

2. **Create GitHub release** (if using GitHub)

3. **Update documentation** with installation instructions

## Authentication Setup

### Option 1: API Tokens (Recommended)

Create `~/.pypirc`:
```ini
[distutils]
index-servers =
    pypi
    testpypi

[pypi]
username = __token__
password = pypi-your-api-token-here

[testpypi]
repository = https://test.pypi.org/legacy/
username = __token__
password = pypi-your-test-api-token-here
```

### Option 2: Interactive Authentication

Twine will prompt for credentials if no `.pypirc` is found.

## Troubleshooting

- **Build fails**: Check `pyproject.toml` syntax and dependencies
- **Upload fails**: Verify credentials and package name availability
- **Import fails**: Check package structure and `__init__.py` files
- **Version conflicts**: Ensure version number is incremented

## Version Management

For future releases:
1. Update version in `pyproject.toml`
2. Update `CHANGELOG.md` (if you have one)
3. Follow the same build and upload process
