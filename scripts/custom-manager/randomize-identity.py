#!/usr/bin/env python3
"""Randomize manager class names and its Android launcher label."""
import re
import secrets
import shutil
import string
import sys
from pathlib import Path

root = Path(sys.argv[1])
app = root / "app"

def random_name(prefix):
    return prefix + "".join(secrets.choice(string.ascii_lowercase) for _ in range(12))

app_class = random_name("A")
activity_class = random_name("L")
label = random_name("App")
names = {"KernelSUApplication": app_class, "MainActivity": activity_class}

for path in app.rglob("*"):
    if not path.is_file() or path.suffix not in {".kt", ".java", ".xml", ".pro", ".cpp", ".h"}:
        continue
    data = path.read_text(encoding="utf-8")
    updated = data
    for old, new in names.items():
        updated = updated.replace(old, new)
    if path.name == "AndroidManifest.xml":
        updated = updated.replace('android:label="@string/app_name"', f'android:label="{label}"')
        updated = updated.replace('android:icon="@mipmap/ic_launcher"', 'android:icon="@drawable/custom_launcher"')
    if updated != data:
        path.write_text(updated, encoding="utf-8")

for old, new in names.items():
    files = list(app.rglob(old + ".kt")) + list(app.rglob(old + ".java"))
    if len(files) != 1:
        raise SystemExit(f"Expected one source file for {old}, found {len(files)}")
    files[0].rename(files[0].with_name(new + files[0].suffix))

home_files = list((app / "src/main/java").rglob("Home.kt"))
if len(home_files) != 1:
    raise SystemExit("Expected exactly one Home.kt")
home = home_files[0]
home_text = home.read_text(encoding="utf-8")
github_url = '    val githubIssueUrl = stringResource(R.string.issue_report_github_link)\n'
github_button = '''                IconButton(onClick = { uriHandler.openUri(githubIssueUrl) }) {
                    Icon(
                        painter = painterResource(R.drawable.ic_github),
                        contentDescription = stringResource(R.string.issue_report_github),
                    )
                }
'''
if home_text.count(github_url) != 1 or home_text.count(github_button) != 1:
    raise SystemExit("GitHub issue button did not match expected source")
home.write_text(home_text.replace(github_url, "").replace(github_button, ""), encoding="utf-8")

brand = re.compile(r"\b(?:kernel[\s_-]*su(?:[\s_-]*next)?|ksun|ksu)\b", re.IGNORECASE)
urls = re.compile(r"https?://[^\s<>\"']+")
strings = re.compile(r"(<string\b[^>]*>)(.*?)(</string>)", re.DOTALL)
for path in (app / "src/main/res").glob("values*/strings.xml"):
    original = path.read_text(encoding="utf-8")
    data = re.sub(r'\s*<string name="issue_report_github_link">.*?</string>', '', original)
    def replace_string(match):
        value = match.group(2)
        pieces = urls.split(value)
        links = urls.findall(value)
        result = brand.sub(label, pieces[0])
        for link, piece in zip(links, pieces[1:]):
            result += link + brand.sub(label, piece)
        return match.group(1) + result + match.group(3)
    updated = strings.sub(replace_string, data)
    if updated != original:
        path.write_text(updated, encoding="utf-8")

manifest = (app / "src/main/AndroidManifest.xml").read_text(encoding="utf-8")
icon = app / "src/main/res/drawable/custom_launcher.xml"
icon.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(Path(__file__).with_name("launcher-icon.xml"), icon)
assert f'android:name=".{app_class}"' in manifest
assert f'android:name=".ui.{activity_class}"' in manifest
assert f'android:label="{label}"' in manifest
assert 'android:icon="@drawable/custom_launcher"' in manifest
print(f"Randomized application class: {app_class}")
print(f"Randomized launcher class: {activity_class}")
print(f"Randomized launcher label: {label}")
