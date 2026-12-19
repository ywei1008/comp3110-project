
from pathlib import Path
from candidate_list import levenshtein_similarity, normalize_text

folder = Path("dataset/Amarjot_Test3/eclipseTest")

old_lines = (
    folder / "PluginSearchScope_1.java"
).read_text(encoding="utf-8-sig").splitlines()

new_lines = (
    folder / "PluginSearchScope_2.java"
).read_text(encoding="utf-8-sig").splitlines()

# XML says old lines 73 and 74 map to new line 65.
old_combined = old_lines[72] + " " + old_lines[73]
new_target = new_lines[64]

similarity = levenshtein_similarity(
    normalize_text(old_combined),
    normalize_text(new_target)
)

print("Combined old lines:")
print(old_combined)

print("\nExpected new line:")
print(new_target)

print("\nCombined similarity:", round(similarity, 4))
