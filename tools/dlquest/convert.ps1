# PSO Episode I & II Plus (GPOJ8P) - Korean download quests
# Downloads the original quest archives (or uses zip files put in this folder)
# and writes Korean memory-card files (.gci).
param([string]$Zip = '', [string]$Out = '', [string]$Serial = '', [switch]$NoPause)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $Zip) { $Zip = Join-Path $here 'zip' }
if (-not $Out) { $Out = Join-Path $here '한글 다운로드 퀘스트' }
$base = 'https://raw.githubusercontent.com/eleriaqueen/psogc-codes-backup/master/PSO%20Ep.1%262/USA/Download%20Quests/'

Add-Type -AssemblyName System.IO.Compression
Add-Type -ReferencedAssemblies 'System.IO.Compression', 'System.IO.Compression.FileSystem' -TypeDefinition @'
using System; using System.IO; using System.IO.Compression; using System.Text; using System.Collections.Generic;
public class V2 {
  uint[] t = new uint[57]; int o;
  public V2(uint seed) {
    uint a = 1, b = seed; t[55] = b;
    for (int v = 0x15; v <= 0x36 * 0x15; v += 0x15) { t[v % 0x37] = a; uint n = unchecked(b - a); b = a; a = n; }
    for (int i = 0; i < 5; i++) Up();
  }
  void Up() { unchecked {
    for (int z = 1; z < 0x19; z++) t[z] -= t[z + 0x1F];
    for (int z = 0x19; z < 0x38; z++) t[z] -= t[z - 0x18]; }
    o = 1; }
  public uint Next() { if (o == 0x38) Up(); return t[o++]; }
}
public static class Q {
  static uint[] ct = Table();
  static uint[] Table() { var r = new uint[256]; for (uint i = 0; i < 256; i++) { uint c = i; for (int k = 0; k < 8; k++) c = (c & 1) != 0 ? 0xEDB88320 ^ (c >> 1) : c >> 1; r[i] = c; } return r; }
  public static uint Crc(byte[] d, int s, int n) { uint c = 0xFFFFFFFF; for (int i = s; i < s + n; i++) c = ct[(c ^ d[i]) & 255] ^ (c >> 8); return ~c; }
  static uint B(byte[] d, int p) { return (uint)(d[p] << 24 | d[p + 1] << 16 | d[p + 2] << 8 | d[p + 3]); }
  static uint L(byte[] d, int p) { return BitConverter.ToUInt32(d, p); }
  static void PB(byte[] d, int p, uint v) { d[p] = (byte)(v >> 24); d[p + 1] = (byte)(v >> 16); d[p + 2] = (byte)(v >> 8); d[p + 3] = (byte)v; }
  static byte[] Cut(byte[] d, int p, int n) { var r = new byte[n]; Array.Copy(d, p, r, 0, n); return r; }
  // words from s to the end; big: big endian, minus: key - x, pad: also the last partial word
  static void Crypt(byte[] d, int s, uint seed, bool big, bool minus, bool pad) {
    var c = new V2(seed);
    for (int i = s; i < d.Length; i += 4) {
      if (i + 4 > d.Length && !pad) break;
      uint x = 0;
      for (int k = 0; k < 4; k++) { uint b = i + k < d.Length ? d[i + k] : 0u; x |= b << (big ? 24 - 8 * k : 8 * k); }
      uint y = c.Next(); x = minus ? unchecked(y - x) : x ^ y;
      for (int k = 0; k < 4 && i + k < d.Length; k++) d[i + k] = (byte)(x >> (big ? 24 - 8 * k : 8 * k));
    }
  }
  static byte[] Shuffle(byte[] d, uint seed, bool enc) {
    var c = new V2(seed); var f = new int[256]; for (int i = 0; i < 256; i++) f[i] = i;
    for (int i = 255; i >= 0; i--) { int k = (int)(((ulong)(uint)(i + 1) * (c.Next() >> 16)) >> 16); int x = f[i]; f[i] = f[k]; f[k] = x; }
    var o = (byte[])d.Clone();
    for (int b = 0; b + 256 <= d.Length; b += 256) for (int z = 0; z < 256; z++) if (enc) o[b + f[z]] = d[b + z]; else o[b + z] = d[b + f[z]];
    return o;
  }
  static byte[] Unprs(byte[] s, int limit) {
    var o = new List<byte>(limit); int p = 0, bits = 0, n = 0;
    Func<int> bit = () => { if (n == 0) { bits = s[p++]; n = 8; } int r = bits & 1; bits >>= 1; n--; return r; };
    while (o.Count < limit) {
      if (bit() == 1) { o.Add(s[p++]); continue; }
      int off, len;
      if (bit() == 1) {
        int a = s[p++]; a |= s[p++] << 8; if (a == 0) break;
        off = (a >> 3) - 8192; len = a & 7; if (len == 0) len = s[p++] + 1; else len += 2;
      } else { len = bit() << 1; len |= bit(); len += 2; off = s[p++] - 256; }
      for (int k = 0; k < len; k++) o.Add(o[o.Count + off]);
    }
    return o.ToArray();
  }
  static byte[] Prs(byte[] d) {
    var o = new List<byte>(); int cp = 0, n = 8;
    Action<int> bit = v => { if (n == 8) { cp = o.Count; o.Add(0); n = 0; } if (v != 0) o[cp] |= (byte)(1 << n); n++; };
    var ix = new Dictionary<int, List<int>>(); int i = 0;
    Action<int> add = q => { if (q + 2 < d.Length) { int h = d[q] | d[q + 1] << 8 | d[q + 2] << 16; List<int> l; if (!ix.TryGetValue(h, out l)) ix[h] = l = new List<int>(); l.Add(q); } };
    while (i < d.Length) {
      int best = 0, bp = 0;
      if (i + 2 < d.Length) { List<int> l; if (ix.TryGetValue(d[i] | d[i + 1] << 8 | d[i + 2] << 16, out l))
        for (int k = l.Count - 1, c = 0; k >= 0 && c < 200; k--, c++) { int q = l[k]; if (i - q > 8190) break; int m = 3; while (m < 256 && i + m < d.Length && d[q + m] == d[i + m]) m++; if (m > best) { best = m; bp = q; } } }
      if (best < 3) { bit(1); o.Add(d[i]); add(i); i++; continue; }
      int off = bp - i;
      if (best <= 5 && off >= -256) { bit(0); bit(0); bit((best - 2) >> 1); bit((best - 2) & 1); o.Add((byte)off); }
      else { bit(0); bit(1); int a = (off & 0x1FFF) << 3; if (best <= 9) a |= best - 2; o.Add((byte)a); o.Add((byte)(a >> 8)); if (best > 9) o.Add((byte)(best - 1)); }
      for (int k = 0; k < best; k++) add(i + k); i += best;
    }
    bit(0); bit(1); o.Add(0); o.Add(0); return o.ToArray();
  }
  public static byte[] Read(byte[] g) {
    uint seed = B(g, 0x5C); int n = (int)B(g, 0x2080); var s = Cut(g, 0x2088, n);
    int size = (int)L(s, 8);
    if (seed == 0) return Unprs(Cut(s, 16, n - 16), size - 8);
    s = Shuffle(s, seed, false); Crypt(s, 0, seed, true, true, false); Crypt(s, 4, B(s, 0), true, false, false);
    uint want = B(s, 4); PB(s, 4, 0); if (Crc(s, 0, n) != want) throw new Exception("quest file checksum");
    size = (int)L(s, 8); uint key = L(s, 12); var b = Cut(s, 16, n - 16); Crypt(b, 0, key, false, false, true);
    return Unprs(b, size - 8);
  }
  public static byte[] Write(byte[] g, byte[] data, int num, uint serial) {
    uint key = 0x20261229; var c = Prs(data); if (Crc(Unprs(c, data.Length), 0, data.Length) != Crc(data, 0, data.Length)) throw new Exception("compression");
    Crypt(c, 0, key, false, false, true);
    var s = new byte[16 + c.Length]; PB(s, 0, key); BitConverter.GetBytes((uint)data.Length + 8).CopyTo(s, 8); BitConverter.GetBytes(key).CopyTo(s, 12); c.CopyTo(s, 16);
    PB(s, 4, Crc(s, 0, s.Length)); Crypt(s, 4, key, true, false, false); Crypt(s, 0, serial, true, true, false); s = Shuffle(s, serial, true);
    int bl = (0x2048 + s.Length + 0x1FFF) / 0x2000; var r = new byte[0x40 + bl * 0x2000];
    Array.Copy(g, r, 0x2080); Encoding.ASCII.GetBytes("GPOJ").CopyTo(r, 0); Encoding.ASCII.GetBytes("PSO______" + num.ToString("000")).CopyTo(r, 8);
    PB(r, 0x5C, 0); r[0x38] = (byte)(bl >> 8); r[0x39] = (byte)bl; PB(r, 0x2080, (uint)s.Length); PB(r, 0x2084, 0); PB(r, 0x2084, Crc(r, 0x40, 0x2048)); s.CopyTo(r, 0x2088);
    return r;
  }
  static string S(BinaryReader r) { return Encoding.UTF8.GetString(r.ReadBytes(r.ReadUInt16())); }
  static byte[] Entry(ZipArchive z, string name) { using (var e = z.GetEntry(name).Open()) using (var m = new MemoryStream()) { e.CopyTo(m); return m.ToArray(); } }
  static BinaryReader Open(string pack) { var m = new MemoryStream(); using (var f = File.OpenRead(pack)) using (var d = new DeflateStream(f, CompressionMode.Decompress)) d.CopyTo(m); m.Position = 0; var r = new BinaryReader(m); if (r.ReadUInt32() != 0x4B4F5350) throw new Exception("quests.dat"); return r; }
  public static string[] Zips(string pack) {
    var l = new List<string>(); using (var r = Open(pack)) for (uint n = r.ReadUInt32(); n > 0; n--) { var z = S(r); if (!l.Contains(z)) l.Add(z); S(r); S(r); S(r); S(r); r.ReadBytes(14); r.ReadBytes(r.ReadInt32()); }
    return l.ToArray();
  }
  public static string[] Run(string pack, string zips, string dir, uint serial) {
    var log = new List<string>(); var open = new Dictionary<string, ZipArchive>();
    try { using (var r = Open(pack)) for (uint n = r.ReadUInt32(); n > 0; n--) {
      string zn = S(r), bn = S(r), dn = S(r), title = S(r), card = S(r); int num = r.ReadUInt16(); uint c1 = r.ReadUInt32(), c2 = r.ReadUInt32(), c3 = r.ReadUInt32(); r.ReadInt32();
      ZipArchive z; if (!open.TryGetValue(zn, out z)) open[zn] = z = ZipFile.OpenRead(Path.Combine(zips, zn));
      byte[] gb = Entry(z, bn), gd = Entry(z, dn), a = Read(gb), dat = Read(gd);
      if (Crc(a, 0, a.Length) != c1 || Crc(dat, 0, dat.Length) != c2) throw new Exception("원본 퀘스트가 다릅니다: " + zn + " " + bn);
      var o = new MemoryStream();
      for (uint k = r.ReadUInt32(); k > 0; k--) { int p = r.ReadInt32(), l = r.ReadInt32(); if (p < 0) o.Write(r.ReadBytes(l), 0, l); else o.Write(a, p, l); }
      var b = o.ToArray(); if (Crc(b, 0, b.Length) != c3) throw new Exception("변환 결과가 다릅니다: " + title);
      string f = Path.Combine(dir, card); Directory.CreateDirectory(f);
      byte[] x = Write(gb, b, num, serial), y = Write(gd, dat, num + 1, serial);
      File.WriteAllBytes(Path.Combine(f, "8P-GPOJ-PSO______" + num.ToString("000") + ".gci"), x);
      File.WriteAllBytes(Path.Combine(f, "8P-GPOJ-PSO______" + (num + 1).ToString("000") + ".gci"), y);
      log.Add(card + "\t" + num.ToString("000") + ", " + (num + 1).ToString("000") + "\t" + ((x.Length + y.Length) / 0x2000) + "블록\t" + title);
    } } finally { foreach (var z in open.Values) z.Dispose(); }
    return log.ToArray();
  }
}
'@

try {
    $pack = Join-Path $here 'quests.dat'
    [void](New-Item -ItemType Directory -Force $Zip)
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    foreach ($z in [Q]::Zips($pack)) {
        $f = Join-Path $Zip $z
        if (-not (Test-Path -LiteralPath $f)) {
            Write-Host "내려받는 중: $z"
            (New-Object Net.WebClient).DownloadFile($base + $z.Replace("(", "%28").Replace(")", "%29"), $f + '.part')
            Move-Item -LiteralPath ($f + '.part') -Destination $f
        }
    }
    $sn = [uint32]0
    if ($Serial) { $sn = [Convert]::ToUInt32($Serial, 16) }
    $log = [Q]::Run($pack, $Zip, $Out, $sn)
    [IO.File]::WriteAllLines((Join-Path $Out '목록.txt'), $log, (New-Object Text.UTF8Encoding $true))
    $log | ForEach-Object { Write-Host $_ }
    Write-Host "`n완료: 퀘스트 $($log.Count)개`n$Out"
} catch {
    Write-Host "`n오류: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host '인터넷 연결을 확인하거나, 읽어주세요.txt의 안내대로 zip 파일을 직접 넣어 주세요.'
    if ($NoPause) { exit 1 }
}
if (-not $NoPause) { [void](Read-Host "`nEnter 키를 누르면 닫힙니다") }
