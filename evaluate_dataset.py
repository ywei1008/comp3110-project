import argparse
import glob
import os

from evaluate_candidates import load_ground_truth
from main import track

def find_pairs(folder):
    #Find every file.xml in the folder or any subfolder, with file_1.* and file_2.*
    pairs = []
    xml_paths = glob.glob(os.path.join(folder, "**", "*.xml"), recursive=True)
    for xml_path in sorted(xml_paths):
        here = os.path.dirname(xml_path)
        name = os.path.splitext(os.path.basename(xml_path))[0]

        old = glob.glob(os.path.join(here, name + "_1.*"))
        new = glob.glob(os.path.join(here, name + "_2.*"))

        label = os.path.relpath(os.path.join(here, name), folder)   # eg. person1/utils

        if old and new:
            pairs.append((label, old[0], new[0], xml_path))
        else:
            print(f"Skipping {label}: could not find {name}_1.* and {name}_2.* next to it")

    return pairs

def is_correct(predicted, expected):
    #split line predicts several new lines -> it's correct if expected line is one of them
    if isinstance(predicted, list):
        return expected in predicted
    return predicted == expected

def evaluate_folder(folder, k=15, threshold=0.50, show_errors=False):
    #evaluates expected value compared to actual output using our code
    total = correct = 0
    print(f"{'Pair':<30}{'Total':>7}{'Correct':>9}{'Incorrect':>11}{'Accuracy':>10}")

    # finds all pairs in folder and loads answer key from .xml
    for name, old_file, new_file, xml_path in find_pairs(folder):
        truth = load_ground_truth(xml_path, "2")
        mapping = track(old_file, new_file, k=k, threshold=threshold)

        pair_correct = 0
        #loop checking our code's answers against .xml answer key
        for old_line, expected in truth.items():
            predicted = mapping.get(old_line, -1)
            if is_correct(predicted, expected):
                pair_correct += 1
            elif show_errors:
                print(f"    {name}: old {old_line} expected {expected}, got {predicted}")

        #finishes pair, adds it to the total, and prints the row
        pair_total = len(truth)
        total += pair_total
        correct += pair_correct
        print(f"{name:<30}{pair_total:>7}{pair_correct:>9}{pair_total - pair_correct:>11}"
              f"{100 * pair_correct / pair_total:>9.2f}%")

    #final row: print all
    if total:
        print(f"{'ALL':<30}{total:>7}{correct:>9}{total - correct:>11}"
              f"{100 * correct / total:>9.2f}%")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder")
    parser.add_argument("--k", type=int, default=15)
    parser.add_argument("--threshold", type=float, default=0.50)
    parser.add_argument("--show-errors", action="store_true")
    args = parser.parse_args()
    evaluate_folder(args.folder, args.k, args.threshold, args.show_errors)