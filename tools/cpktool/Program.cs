using System;
using System.Collections.Generic;
using System.IO;
using LibCPK;

class Program
{
    static int Main(string[] args)
    {
        // usage: cpktool <original.cpk> <output.cpk> <map.tsv>
        if (args.Length != 3) { Console.Error.WriteLine("usage: cpktool src out map"); return 2; }
        string src = Path.GetFullPath(args[0]);
        string dst = Path.GetFullPath(args[1]);
        var map = new Dictionary<string, string>();
        foreach (string line in File.ReadLines(args[2]))
        {
            if (line.Length == 0 || line[0] == '#') continue;
            string[] p = line.Split('\t');
            map[p[0]] = Path.GetFullPath(p[1]);
        }
        if (File.Exists(dst)) File.Delete(dst);
        var cpk = new CPK();
        if (!cpk.ReadCPK(src)) { Console.Error.WriteLine("ReadCPK failed"); return 3; }
        Console.WriteLine("source entries=" + cpk.fileTable.Count + " replacements=" + map.Count);
        var patch = new PatchCPK(cpk, src);
        patch.Patch(dst, false, map);
        Console.WriteLine("written " + dst + " bytes=" + new FileInfo(dst).Length);
        return 0;
    }
}
