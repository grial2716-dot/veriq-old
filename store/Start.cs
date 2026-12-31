using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Threading;
using Windows.ApplicationModel;

[assembly: AssemblyTitle("VERIQ")]
[assembly: AssemblyProduct("VERIQ")]
[assembly: AssemblyCompany("VERIQ")]
[assembly: AssemblyVersion("18.0.0.0")]

// The Microsoft Store starts one exe. This one starts the Python that lies beside it. "VERIQ Autopilot.exe" is the same program:
// Windows starts it at logon, when the person switched that on. With --boot it reads or sets that switch, because in the Store the registry does not count.
static class Start {
    static T Wait<T>(Windows.Foundation.IAsyncOperation<T> job) {
        while (job.Status == Windows.Foundation.AsyncStatus.Started) Thread.Sleep(10);
        return job.GetResults();
    }
    static int Boot(string what) {   // 1 on, 0 off, 2 off and only the person may switch it on in Windows, 3 on by the rules of a company, 9 not known
        try {
            StartupTask task = Wait(StartupTask.GetAsync("VeriqAutopilot"));
            StartupTaskState now = task.State;
            if (what == "on") now = Wait(task.RequestEnableAsync());
            if (what == "off") { task.Disable(); now = task.State; }
            return now == StartupTaskState.Enabled ? 1 : now == StartupTaskState.Disabled ? 0 : now == StartupTaskState.DisabledByUser || now == StartupTaskState.DisabledByPolicy ? 2 : 3;
        } catch (Exception) { return 9; }
    }
    [STAThread]
    static int Main(string[] asked) {
        if (asked.Length == 2 && asked[0] == "--boot") return Boot(asked[1]);
        string me = Assembly.GetExecutingAssembly().Location, home = Path.GetDirectoryName(me);
        string more = Path.GetFileNameWithoutExtension(me).EndsWith("Autopilot") ? " --autopilot" : "";
        Process.Start(new ProcessStartInfo(Path.Combine(home, "python", "pythonw.exe"), "\"" + Path.Combine(home, "app", "app.pyw") + "\"" + more) { UseShellExecute = false, WorkingDirectory = Path.Combine(home, "app") });
        return 0;
    }
}
