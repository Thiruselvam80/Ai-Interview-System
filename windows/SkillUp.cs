using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;

[assembly: AssemblyTitle("SkillUp")]
[assembly: AssemblyDescription("Smart Interview Evaluator")]
[assembly: AssemblyVersion("2.0.0.0")]

internal static class SkillUp {
    static int Main(string[] args) {
        string root = AppDomain.CurrentDomain.BaseDirectory;
        bool test = Array.IndexOf(args, "--self-test") >= 0;
        string options = @"-I -B -X utf8 -u app\launcher.pyc" + (test ? " --self-test" : "");
        int result = 1;
        try {
            if (!Console.IsOutputRedirected) Console.Title = "SkillUp | Interview Studio";
            Console.WriteLine("SkillUp    Smart Interview Evaluator 2.0\nStarting the local app...");
            var info = new ProcessStartInfo(Path.Combine(root, @"runtime\python.exe"), options);
            info.WorkingDirectory = root;
            info.UseShellExecute = false;
            Console.CancelKeyPress += delegate(object sender, ConsoleCancelEventArgs e) {
                e.Cancel = true;
            };
            using (var child = Process.Start(info)) {
                child.WaitForExit();
                result = child.ExitCode;
            }
        } catch (Exception e) {
            Console.Error.WriteLine(e.Message);
        }
        if (result != 0 && !test && !Console.IsInputRedirected) {
            Console.WriteLine("Could not run SkillUp. Extract the whole ZIP to a writable folder.");
            Console.WriteLine("Press Enter to close.");
            Console.ReadLine();
        }
        return result;
    }
}
