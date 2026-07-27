using System.Diagnostics;

// ─────────────────────────────────────────────────────────────────────────────
// OcrBatch — OCRmyPDF 일괄 처리 오케스트레이터 (고정밀 기본값 + 진행도 표시)
//
//   폴더 안의 PDF들을 순회하며 OCRmyPDF로 "검색 가능한 PDF"를 생성한다.
//   OCR 정확도는 어느 모드에서도 동일하다(고정밀 tessdata_best + --redo-ocr).
//   공통:
//   - 언어: kor+eng (한+영 혼합)
//   - tessdata_best 고정밀 한글/영문 모델 강제 사용 (TESSDATA_PREFIX)
//   - --redo-ocr : 이미 OCR 레이어가 있어도 지우고 고정밀 모델로 재인식.
//                  ※ 스캐너/이전 OCR이 넣은 저품질 텍스트가 그대로 남는 문제를 해결.
//   - --rotate-pages : 뒤집힌 페이지 자동 회전(osd 모델)
//
//   출력 모드(3번째 인자, 정확도와 무관 · 용량 vs 화질만 다름):
//   - full  (기본) : --output-type pdf. 재압축 없음 → 원본 화질 100% 보존(파일 큼).
//   - small        : --output-type pdfa + --optimize 3. Ghostscript가 JPEG를 재압축
//                    → 용량 약 절반, 화질 약간 저하, PDF/A 보관표준.
//                    ※ Ghostscript 10.6+ 는 JPEG 손상 버그가 있어 경고 후 진행.
//
//   사용: OcrBatch <입력폴더> <출력폴더> [full|small]
// ─────────────────────────────────────────────────────────────────────────────

const string BestTessdata = @"D:\books\tessdata_best";

if (args.Length < 2)
{
    Console.WriteLine("사용법: OcrBatch <입력폴더> <출력폴더> [full|small]");
    Console.WriteLine("  full(기본): 원본 화질 보존 / small: 용량 절반(PDF/A 재압축)");
    return 1;
}

string inputDir = args[0];
string outputDir = args[1];
string mode = args.Length >= 3 ? args[2].Trim().ToLowerInvariant() : "full";
if (mode != "full" && mode != "small")
{
    Console.WriteLine($"알 수 없는 모드: {args[2]} (full 또는 small 만 가능)");
    return 1;
}

if (!Directory.Exists(inputDir))
{
    Console.WriteLine($"입력 폴더가 없습니다: {inputDir}");
    return 1;
}
Directory.CreateDirectory(outputDir);

if (!CanRun("ocrmypdf", "--version", out var ver))
{
    Console.WriteLine("ocrmypdf 를 찾을 수 없습니다. 'pip install ocrmypdf' 후 PATH 를 확인하세요.");
    return 1;
}
Console.WriteLine($"OCRmyPDF: {ver.Trim()}");

string korBest = Path.Combine(BestTessdata, "kor.traineddata");
if (!File.Exists(korBest))
{
    Console.WriteLine($"고정밀 한글 모델이 없습니다: {korBest}");
    Console.WriteLine("아래 명령으로 tessdata_best 모델을 받은 뒤 다시 실행하세요(PowerShell):");
    Console.WriteLine($"  mkdir \"{BestTessdata}\"");
    Console.WriteLine($"  curl -L -o \"{BestTessdata}\\kor.traineddata\" https://github.com/tesseract-ocr/tessdata_best/raw/main/kor.traineddata");
    Console.WriteLine($"  curl -L -o \"{BestTessdata}\\eng.traineddata\" https://github.com/tesseract-ocr/tessdata_best/raw/main/eng.traineddata");
    Console.WriteLine($"  curl -L -o \"{BestTessdata}\\osd.traineddata\" https://github.com/tesseract-ocr/tessdata_best/raw/main/osd.traineddata");
    return 1;
}
Console.WriteLine($"고정밀 모델: {BestTessdata} (tessdata_best)");

var (gsFound, gsBin, gsVer) = FindGhostscript();
Console.WriteLine(gsFound
    ? $"Ghostscript: {gsVer}{(gsBin == "" ? " (PATH)" : $" → PATH 주입: {gsBin}")}"
    : "Ghostscript 없음(full 모드 무손실 압축만 생략, OCR엔 영향 없음)");

if (mode == "small")
{
    if (!gsFound)
    {
        Console.WriteLine("small 모드는 Ghostscript가 필요합니다. 'choco install ghostscript'(관리자) 후 다시 실행하세요.");
        return 1;
    }
    if (GsRisky(gsVer))
    {
        Console.WriteLine($"⚠ 경고: Ghostscript {gsVer} 에는 JPEG 손상 버그가 있습니다(10.6+). small 압축 시 스캔 이미지가 깨질 수 있습니다.");
        Console.WriteLine("  안전한 압축을 원하면 10.5.x 이하로 다운그레이드 권장(관리자):");
        Console.WriteLine("  choco install ghostscript --version=10.5.1 --allow-downgrade -y");
    }
}
Console.WriteLine(mode == "small"
    ? "모드: small (용량 절반, PDF/A 재압축)"
    : "모드: full (원본 화질 보존, 재압축 없음)");

var pdfs = Directory.GetFiles(inputDir, "*.pdf", SearchOption.TopDirectoryOnly)
                    .OrderBy(p => p).ToArray();
if (pdfs.Length == 0)
{
    Console.WriteLine($"입력 폴더에 PDF가 없습니다: {inputDir}");
    return 1;
}
Console.WriteLine($"대상 {pdfs.Length}권 (정확도/화질 우선 고정밀 모드)\n");

int ok = 0, skip = 0, fail = 0;
var failed = new List<string>();
var totalSw = Stopwatch.StartNew();
var fileDurations = new List<TimeSpan>();

for (int i = 0; i < pdfs.Length; i++)
{
    string src = pdfs[i];
    string name = Path.GetFileName(src);
    string dst = Path.Combine(outputDir, name);

    int done = i;
    double frac = (double)done / pdfs.Length;
    string eta = EtaText(fileDurations, pdfs.Length - i);
    Console.WriteLine($"[{i + 1}/{pdfs.Length}] {Bar(frac)} {frac:P0}  경과 {Hms(totalSw.Elapsed)}{eta}");

    if (File.Exists(dst))
    {
        Console.WriteLine($"   ↷ 건너뜀: {name} (결과 이미 존재)\n");
        skip++;
        continue;
    }

    long srcSize = new FileInfo(src).Length;
    Console.WriteLine($"   ▶ {name} ({Mb(srcSize)} MB) — 고정밀 OCR 실행 중...\n");

    var sw = Stopwatch.StartNew();
    int exit = RunOcr(BuildArgs(src, dst, mode, gsFound), BestTessdata, gsBin);
    sw.Stop();
    fileDurations.Add(sw.Elapsed);

    if (exit != 0)
    {
        Console.WriteLine($"\n   ✗ 실패: {name} (ocrmypdf 코드 {exit}, 위 로그 참고)\n");
        fail++; failed.Add(name);
        if (File.Exists(dst)) File.Delete(dst);
        continue;
    }

    long dstSize = new FileInfo(dst).Length;
    double ratio = srcSize > 0 ? (double)dstSize / srcSize : 0;
    Console.WriteLine($"\n   ✓ 완료: {name}  ({Mb(dstSize)} MB, 원본 대비 {ratio:P0}, {Hms(sw.Elapsed)} 소요)\n");
    ok++;
}

totalSw.Stop();
Console.WriteLine("──────────────────────────────");
Console.WriteLine($"완료 {ok} / 건너뜀 {skip} / 실패 {fail}  (총 {Hms(totalSw.Elapsed)})");
if (failed.Count > 0)
    Console.WriteLine("실패 목록:\n" + string.Join("\n", failed.Select(f => "  - " + f)));
return fail == 0 ? 0 : 2;


// ── 헬퍼 ─────────────────────────────────────────────────────────────────────

static string BuildArgs(string src, string dst, string mode, bool hasGhostscript)
{
    var a = new List<string>
    {
        "-l", "kor+eng",
        "--redo-ocr",
        "--rotate-pages",
    };
    if (mode == "small")
    {
        a.Add("--output-type"); a.Add("pdfa");
        a.Add("--optimize"); a.Add("3");
    }
    else
    {
        // 재압축 없음. Ghostscript가 있을 때만 무손실 최적화(없으면 0)
        a.Add("--output-type"); a.Add("pdf");
        a.Add("--optimize"); a.Add(hasGhostscript ? "1" : "0");
    }
    a.Add(Quote(src));
    a.Add(Quote(dst));
    return string.Join(" ", a);
}

static int RunOcr(string arguments, string tessdataPrefix, string gsBinDir)
{
    var psi = new ProcessStartInfo
    {
        FileName = "ocrmypdf",
        Arguments = arguments,
        RedirectStandardError = false,
        RedirectStandardOutput = false,
        UseShellExecute = false,
    };
    psi.Environment["TESSDATA_PREFIX"] = tessdataPrefix;
    if (!string.IsNullOrEmpty(gsBinDir))
        psi.Environment["PATH"] = gsBinDir + ";" + Environment.GetEnvironmentVariable("PATH");
    using var p = Process.Start(psi)!;
    p.WaitForExit();
    return p.ExitCode;
}

static (bool found, string binDir, string version) FindGhostscript()
{
    if (CanRun("gswin64c", "--version", out var v))
        return (true, "", v.Trim());
    foreach (var root in new[] { @"C:\Program Files\gs", @"C:\Program Files (x86)\gs" })
    {
        if (!Directory.Exists(root)) continue;
        foreach (var dir in Directory.GetDirectories(root).OrderByDescending(d => d))
        {
            string binDir = Path.Combine(dir, "bin");
            string exe = Path.Combine(binDir, "gswin64c.exe");
            if (File.Exists(exe) && CanRun(exe, "--version", out var v2))
                return (true, binDir, v2.Trim());
        }
    }
    return (false, "", "");
}

static bool GsRisky(string ver)
{
    var parts = ver.Split('.');
    if (parts.Length >= 2 && int.TryParse(parts[0], out var maj) && int.TryParse(parts[1], out var min))
        return maj > 10 || (maj == 10 && min >= 6);
    return false;
}

static bool CanRun(string file, string arguments, out string stdout)
{
    stdout = "";
    try
    {
        var psi = new ProcessStartInfo
        {
            FileName = file, Arguments = arguments,
            RedirectStandardOutput = true, RedirectStandardError = true,
            UseShellExecute = false, CreateNoWindow = true,
        };
        using var p = Process.Start(psi)!;
        stdout = p.StandardOutput.ReadToEnd();
        p.StandardError.ReadToEnd();
        p.WaitForExit();
        return p.ExitCode == 0;
    }
    catch { return false; }
}

static string Quote(string s) => "\"" + s + "\"";
static string Mb(long bytes) => (bytes / 1024.0 / 1024.0).ToString("0.0");

static string Bar(double frac, int width = 24)
{
    frac = Math.Clamp(frac, 0, 1);
    int filled = (int)Math.Round(frac * width);
    return "[" + new string('#', filled) + new string('-', width - filled) + "]";
}

static string Hms(TimeSpan t) =>
    t.TotalHours >= 1 ? $"{(int)t.TotalHours}h{t.Minutes:00}m{t.Seconds:00}s"
                      : $"{t.Minutes:00}m{t.Seconds:00}s";

static string EtaText(List<TimeSpan> durations, int remaining)
{
    if (durations.Count == 0 || remaining <= 0) return "";
    double avgSec = durations.Average(d => d.TotalSeconds);
    return $"  예상 잔여 {Hms(TimeSpan.FromSeconds(avgSec * remaining))}";
}
