# Χρήση: python3 plot.py  (στον φάκελο που έχει το results.csv)
import csv
import matplotlib
matplotlib.use("Agg")   # αποθήκευση σε αρχεία, χωρίς παράθυρο
import matplotlib.pyplot as plt


def save(name, xlabel, ylabel, title):
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.title(title)
    plt.grid(True)
    plt.legend()
    plt.savefig(name, dpi=150, bbox_inches="tight")
    plt.close()
    print("Δημιουργήθηκε:", name)


# ---------- Άσκηση 2.2 ----------
def plot_spmv(rows):
    base_n = max(int(r["n"]) for r in rows)
    base = {"n": base_n, "sparsity": 90, "iters": 10, "threads": 4}

    # κρατάμε τις γραμμές όπου αλλάζει μόνο η παράμετρος key
    def select(key):
        found = {}
        for r in rows:
            same = True
            for other in base:
                if other != key and int(r[other]) != base[other]:
                    same = False
            if same:
                found[int(r[key])] = r
        xs = sorted(found)
        return xs, [found[x] for x in xs]

    # επιτάχυνση ως προς τα νήματα
    xs, data = select("threads")
    for name, label in [("build", "Κατασκευή CSC"), ("csc", "SpMV CSC"), ("dense", "SpMV πυκνός")]:
        speedup = [float(r[name + "_serial"]) / float(r[name + "_parallel"]) for r in data]
        plt.plot(xs, speedup, marker="o", label=label)
    title = f"n={base_n}, sparsity=90%, iters=10"
    save("spmv_speedup.png", "Νήματα", "Επιτάχυνση", title)

    # CSC (μαζί με την κατασκευή) έναντι πυκνού
    settings = [
        ("sparsity", "Ποσοστό μηδενικών (%)", f"n={base_n}, iters=10, 4 νήματα"),
        ("iters", "Επαναλήψεις", f"n={base_n}, sparsity=90%, 4 νήματα"),
        ("n", "Διάσταση n", "sparsity=90%, iters=10, 4 νήματα"),
    ]
    for key, xlabel, title in settings:
        xs, data = select(key)
        total = [float(r["build_parallel"]) + float(r["csc_parallel"]) for r in data]
        dense = [float(r["dense_parallel"]) for r in data]
        plt.plot(xs, total, marker="o", label="CSC (κατασκευή + SpMV)")
        plt.plot(xs, dense, marker="s", label="Πυκνός")
        save(f"spmv_{key}.png", xlabel, "Χρόνος (s)", title)


with open("results.csv") as f:
    rows = list(csv.DictReader(f))

if len(rows) == 0:
    print("Το results.csv είναι άδειο")
else:
    plot_spmv(rows)
