import difflib
import sys


# Compare the old and new files
def compare(file1, file2):
    
    with open(file1, encoding="utf-8-sig") as f:
        old = f.readlines()

   
    with open(file2, encoding="utf-8-sig") as f:
        new = f.readlines()

    
    old_lines = [line.strip() for line in old]
    new_lines = [line.strip() for line in new]

    diff = difflib.ndiff(old_lines, new_lines)

    matched = []     
    old_left = []   
    new_left = []    


    old_number = 0
    new_number = 0

    
    for line in diff:
        
        if line.startswith("  "):
            old_number += 1
            new_number += 1
            matched.append((old_number, new_number))

        
        elif line.startswith("- "):
            old_number += 1
            old_left.append((old_number, line[2:]))

        
        elif line.startswith("+ "):
            new_number += 1
            new_left.append((new_number, line[2:]))


    return matched, old_left, new_left



if __name__ == "__main__":
    matched, old_left, new_left = compare(
        sys.argv[1], sys.argv[2]
    )

    
    print("Unchanged line mappings:")
    for old_line, new_line in matched:
        print(old_line, ">", new_line)

    
    print("\nOld lines that do not match:")
    print(old_left)

    
    print("\nNew lines that do not match:")
    print(new_left)