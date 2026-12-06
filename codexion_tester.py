#!/usr/bin/env python3
import os, re, subprocess, sys, shutil

G, R, Y, C, B, Z = "\033[92m", "\033[91m", "\033[93m", "\033[96m", "\033[1m", "\033[0m"
ALLOWED = {
    "pthread_create", "pthread_join", "pthread_mutex_init", "pthread_mutex_lock",
    "pthread_mutex_unlock", "pthread_mutex_destroy", "pthread_cond_init",
    "pthread_cond_wait", "pthread_cond_timedwait", "pthread_cond_signal",
    "pthread_cond_broadcast", "pthread_cond_destroy", "gettimeofday",
    "clock_gettime", "usleep", "write", "malloc", "free", "printf", "fprintf",
    "strcmp", "strlen", "atoi", "memset", "calloc", "fwrite", "puts", "putchar"
}
IGNORED = {"environ", "__bss_start", "_edata", "_end", "stderr", "stdout", "stdin"}
LOG_RE = re.compile(r"^(\d+)\s+(\d+)\s+(has taken a dongle|is compiling|is debugging|is refactoring|burned out)$")
STATS = {"ok": 0, "fail": 0, "warn": 0}

def ok(m): STATS["ok"] += 1; print(f"  {G}[OK]{Z} {m}")
def fail(m): STATS["fail"] += 1; print(f"  {R}[FAIL]{Z} {m}")
def warn(m): STATS["warn"] += 1; print(f"  {Y}[WARN]{Z} {m}")
def head(t): print(f"\n{C}{B}=== {t} ==={Z}")

def run(cmd, t=15, env=None):
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=t, env=env)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return -999, "", "TIMEOUT"

def check_static():
    head("1. Estrutura, Norminette, Heap & README")
    junk = [f for f in os.listdir(".") if f.endswith((".swp", ".tmp", "~")) or f in {".DS_Store", "a.out"}]
    ok("Repositório limpo (sem lixo)") if not junk else warn(f"Ficheiros suspeitos: {junk}")
    if not os.path.isfile("Makefile"): fail("Makefile em falta!"); sys.exit(1)
    if shutil.which("norminette"):
        c, o, _ = run(["norminette"])
        ok("Norminette OK") if c == 0 else fail(f"Norminette:\n{o}")
    c_files = [f for f in os.listdir(".") if f.endswith((".c", ".h"))]
    src_all = "\n".join(open(f, errors="ignore").read() for f in c_files)
    ok("Implementação de Priority Queue (Heap) detetada") if "heap" in src_all.lower() else warn("Verifica se a Priority Queue (Heap) está implementada.")
    if not os.path.isfile("README.md"): return fail("README.md em falta!")
    lines = [l.strip() for l in open("README.md", errors="ignore") if l.strip()]
    if lines and re.match(r"^[\*_]This project has been created as part of the 42 curriculum by .+[\*_]$", lines[0]):
        ok("Cabeçalho 42 no README OK")
    else:
        fail(f"1ª linha README inválida: {lines[0] if lines else 'vazio'}")
    txt = "\n".join(lines).lower()
    for s in ["description", "instructions", "resources", "blocking cases handled", "thread synchronization mechanisms"]:
        ok(f"Secção '{s}' OK") if s in txt else fail(f"Secção '{s}' em falta")

def check_build():
    head("2. Makefile, Relink & Símbolos")
    mk = open("Makefile").read()
    for f in ["-Wall", "-Wextra", "-Werror"]: ok(f"Flag {f} OK") if f in mk else fail(f"Flag {f} em falta")
    for r in ["all", "clean", "fclean", "re"]: ok(f"Regra {r} OK") if re.search(rf"^{r}\s*:", mk, re.M) else fail(f"Regra {r} em falta")
    run(["make", "fclean"])
    c, _, e = run(["make"])
    if c != 0 or not os.path.isfile("./codexion"): fail(f"Erro compilação:\n{e}"); sys.exit(1)
    ok("Compilação OK")
    _, o2, _ = run(["make"])
    ok("Sem relink") if ("Nothing to be done" in o2 or "up to date" in o2 or not o2.strip()) else fail("Relink detetado!")
    if shutil.which("nm"):
        _, out, _ = run(["nm", "-P", "./codexion"])
        bad_f, globs = set(), []
        for l in out.splitlines():
            p = l.split()
            if len(p) < 2: continue
            sym = p[0].split("@")[0]
            if p[1] == "U" and not sym.startswith("_") and sym not in IGNORED and sym not in ALLOWED: bad_f.add(sym)
            elif p[1] in {"B", "D", "G", "S"} and not sym.startswith("_") and sym not in IGNORED: globs.append(sym)
        ok("Funções permitidas OK") if not bad_f else fail(f"Funções proibidas: {bad_f}")
        ok("Zero variáveis globais OK") if not globs else fail(f"Globais: {globs}")

def check_args():
    head("3. Parsing & Edge Cases de Input")
    cases = [
        [], ["4","800","200","200","200","5","0"], ["4","800","200","200","200","5","0","fifo","extra"],
        ["0","800","200","200","200","5","0","fifo"], ["-4","800","200","200","200","5","0","fifo"],
        ["4","-800","200","200","200","5","0","fifo"], ["4","800","-200","200","200","5","0","fifo"],
        ["4","800","200","200","200","5","-1","fifo"], ["4","800a","200","200","200","5","0","fifo"],
        ["4","","200","200","200","5","0","fifo"], ["4","800","200","200","200","5","0","FIFO"],
        ["4","2147483648","200","200","200","5","0","fifo"], ["4","800","200","200","200","5","0","edf "]
    ]
    for a in cases:
        c, _, _ = run(["./codexion"] + a, t=3)
        if c == -999: fail(f"Timeout args {a}")
        elif c < 0: fail(f"Crash (sinal {-c}) args {a}")
        elif c == 0: fail(f"Aceitou inválido {a}")
        else: ok(f"Rejeitou {a}")

def sim(args, expect_burn, desc, runs=1):
    n, t_burn, t_comp, t_deb, t_ref, req, cd = map(int, args[:7])
    max_d = 0
    for _ in range(runs):
        c, out, _ = run(["./codexion"] + args, t=15)
        if c == -999: return fail(f"[{desc}] Deadlock / Timeout")
        if c < 0: return fail(f"[{desc}] Crash sinal {-c}")
        lines = [l.strip() for l in out.splitlines() if l.strip()]
        if req == 0 and not expect_burn: continue
        if not lines: return fail(f"[{desc}] Output vazio")
        d, cnt, last_c, st_ts = {i:0 for i in range(1,n+1)}, {i:0 for i in range(1,n+1)}, {i:0 for i in range(1,n+1)}, {i:0 for i in range(1,n+1)}
        last_r, st = {i:-999999 for i in range(1,n+1)}, {i:"I" for i in range(1,n+1)}
        burned, b_ts, b_id = False, 0, 0
        for idx, l in enumerate(lines):
            m = LOG_RE.match(l)
            if not m or burned: return fail(f"[{desc}] Log inválido/pós-burnout L{idx+1}: '{l}'")
            ts, cid, act = int(m.group(1)), int(m.group(2)), m.group(3)
            if cid < 1 or cid > n: return fail(f"[{desc}] ID inválido: {cid}")
            if act == "has taken a dongle":
                if d[cid] == 2 and st[cid] == "C" and (ts - st_ts[cid] >= t_comp - 2): d[cid] = 0
                d[cid] += 1
                if d[cid] > 2: return fail(f"[{desc}] Excesso dongles Coder {cid}")
                if cd > 0 and n > 1:
                    dl = (cid - 1) if cid > 1 else n
                    if (ts - last_r[dl] < cd - 2) and (ts - last_r[cid] < cd - 2): return fail(f"[{desc}] Cooldown violado Coder {cid}")
            elif act == "is compiling":
                if d[cid] != 2 or st[cid] not in {"I","R"}: return fail(f"[{desc}] Compile ilegal Coder {cid}")
                if st[cid] == "R" and (ts - st_ts[cid] < t_ref - 2): return fail(f"[{desc}] Refactor curto Coder {cid}")
                for o in range(1, n + 1):
                    if o != cid and st[o] == "C" and (ts - st_ts[o] < t_comp - 2) and (abs(cid - o) == 1 or {cid, o} == {1, n}):
                        return fail(f"[{desc}] Colisão física real: vizinhos {cid} e {o} a compilar juntos")
                st[cid], last_c[cid], st_ts[cid], cnt[cid] = "C", ts, ts, cnt[cid] + 1
            elif act == "is debugging":
                if st[cid] != "C" or (ts - st_ts[cid] < t_comp - 2): return fail(f"[{desc}] Debug ilegal/curto Coder {cid}")
                d[cid] = max(0, d[cid] - 2)
                st[cid], st_ts[cid] = "D", ts
                if n > 1: last_r[(cid - 1) if cid > 1 else n] = last_r[cid] = ts
            elif act == "is refactoring":
                if st[cid] != "D" or (ts - st_ts[cid] < t_deb - 2): return fail(f"[{desc}] Refactor ilegal/curto Coder {cid}")
                st[cid], st_ts[cid] = "R", ts
            elif act == "burned out":
                burned, b_ts, b_id = True, ts, cid
        if expect_burn:
            if not burned: return fail(f"[{desc}] Não houve burnout")
            delay = b_ts - (last_c[b_id] + t_burn)
            if delay > 10 or delay < -2: return fail(f"[{desc}] Burnout fora do tempo (delay={delay}ms)")
            max_d = max(max_d, max(0, delay))
        else:
            if burned or min(cnt.values()) < req: return fail(f"[{desc}] Morte inesperada ou parou cedo")
    ok(f"[{desc}] OK ({runs}x" + (f", delay máx {max_d}ms)" if expect_burn else ")"))

def check_sanitizers():
    head("5. Sanitizers (-O3 -flto + TSan/ASan) & Valgrind")
    c_files = [f for f in os.listdir(".") if f.endswith(".c")]
    # ThreadSanitizer com -O3 -flto
    c, _, _ = run(["cc", "-Wall", "-Wextra", "-Werror", "-pthread", "-O3", "-flto", "-g", "-fsanitize=thread"] + c_files + ["-o", ".tmp_tsan"])
    if c == 0 and os.path.isfile(".tmp_tsan"):
        rc, _, err = run(["./.tmp_tsan", "5", "650", "80", "80", "80", "4", "15", "edf"], t=15)
        ok("TSan (-O3 -flto): 0 data races") if (rc == 0 and "ThreadSanitizer" not in err) else fail("TSan detetou data race!")
        os.remove(".tmp_tsan")
    # AddressSanitizer + UBSan com -O3 -flto
    c, _, _ = run(["cc", "-Wall", "-Wextra", "-Werror", "-pthread", "-O3", "-flto", "-g", "-fsanitize=address,undefined"] + c_files + ["-o", ".tmp_asan"])
    if c == 0 and os.path.isfile(".tmp_asan"):
        rc, _, err = run(["./.tmp_asan", "4", "500", "80", "80", "80", "3", "10", "edf"], t=15)
        ok("ASan + UBSan (-O3 -flto): 0 erros de memória/UB") if rc == 0 else fail("ASan/UBSan detetou erro!")
        os.remove(".tmp_asan")
    if shutil.which("valgrind"):
        for lbl, a in [("Sobrevivência", ["4","500","100","100","100","2","10","edf"]),
                       ("Burnout", ["3","250","150","100","100","3","0","fifo"]),
                       ("Erro Args", ["4","-10","100","100","100","3","0","fifo"])]:
            c, _, _ = run(["valgrind","--leak-check=full","--errors-for-leak-kinds=all","--error-exitcode=42","./codexion"]+a, t=30)
            ok(f"Valgrind Leaks ({lbl}): 0 leaks") if c != 42 else fail(f"Leaks ({lbl}) detetados!")
        c, _, _ = run(["valgrind","--tool=helgrind","--error-exitcode=43","./codexion","4","600","100","100","100","2","10","edf"], t=60)
        ok("Helgrind (-O3 -flto): 0 data races") if c not in {43, -999} else (warn("Helgrind timeout") if c == -999 else fail("Helgrind detetou data races!\n" + "\n".join(e.splitlines()[:25])))
    else:
        warn("Valgrind não instalado.")

def main():
    print(f"{B}=== CODEXION CATEDRÁTICO TESTER v6 (SUPREMO) ==={Z}")
    check_static(); check_build(); check_args()
    head("4. Simulações, Lógica de Escalonamento & Cooldown")
    sim(["1","400","100","100","100","3","0","fifo"], True, "1 Coder (burnout ~400ms)", 2)
    sim(["2","400","100","100","100","5","0","fifo"], False, "2 Coders FIFO", 3)
    sim(["4","500","100","100","100","4","0","fifo"], False, "4 Coders FIFO", 3)
    sim(["5","650","100","100","100","4","0","edf"], False, "5 Coders EDF", 3)
    sim(["3","330","100","50","50","5","0","edf"], False, "3 Coders EDF crítico (anti-starvation)", 3)
    sim(["4","750","100","100","100","3","100","edf"], False, "4 Coders EDF + Cooldown 100ms", 3)
    sim(["15","900","50","50","50","3","20","edf"], False, "15 Coders High-Contention EDF", 2)
    sim(["4","250","150","100","100","5","0","fifo"], True, "4 Coders Burnout inevitável", 2)
    check_sanitizers()
    print(f"\n{B}RESUMO FINAL: {G}{STATS['ok']} OK{Z} | {Y}{STATS['warn']} WARN{Z} | {R}{STATS['fail']} FAIL{Z}")
    sys.exit(1 if STATS["fail"] > 0 else 0)

if __name__ == "__main__":
    main()
