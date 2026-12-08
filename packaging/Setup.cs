using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;

[assembly: AssemblyTitle("ModIsle Setup")]
[assembly: AssemblyProduct("ModIsle")]
[assembly: AssemblyCompany("ArcadiaE")]
[assembly: AssemblyDescription("ModIsle for Windows")]
[assembly: AssemblyVersion("0.2.1.0")]
[assembly: AssemblyFileVersion("0.2.1.0")]

internal sealed class Setup : Form
{
    private readonly Dictionary<string,string> chinese;
    private readonly Label product = new Label();
    private readonly ComboBox language = new ComboBox();
    private readonly Label heading = new Label(), message = new Label();
    private readonly Button primary = new Button(), cancel = new Button();
    private readonly ProgressBar progress = new ProgressBar();
    private bool busy, complete;
    private static string Executable {
        get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                                  @"Programs\ModIsle\ModIsle.exe"); }
    }

    private Setup()
    {
        using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("setup.zh.json"))
        using (var reader = new StreamReader(stream))
            chinese = new JavaScriptSerializer().Deserialize<Dictionary<string,string>>(reader.ReadToEnd());
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        AutoScaleMode = AutoScaleMode.Dpi;
        ClientSize = new Size(550, 315);
        StartPosition = FormStartPosition.CenterScreen;
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        Font = new Font("Segoe UI", 10);
        BackColor = Color.FromArgb(23,29,45);
        ForeColor = Color.White;
        product.ForeColor = Color.FromArgb(153,228,212);
        product.AutoSize = true;
        product.Location = new Point(26,24);
        language.SetBounds(370,18,150,32);
        language.DropDownStyle = ComboBoxStyle.DropDownList;
        language.Items.AddRange(new object[] {"English",chinese["Simplified Chinese"]});
        heading.Font = new Font(Font.FontFamily,22,FontStyle.Bold);
        heading.SetBounds(26,73,500,50);
        message.SetBounds(28,135,491,65);
        progress.SetBounds(28,211,490,6);
        progress.Visible = false;
        primary.SetBounds(328,249,192,42);
        cancel.SetBounds(210,249,108,42);
        primary.BackColor = Color.FromArgb(184,174,255);
        primary.ForeColor = cancel.ForeColor = Color.FromArgb(23,29,45);
        cancel.BackColor = Color.WhiteSmoke;
        primary.FlatStyle = cancel.FlatStyle = FlatStyle.Flat;
        Controls.AddRange(new Control[] {product,language,heading,message,progress,primary,cancel});
        language.SelectedIndexChanged += (s,e) => RefreshLabels();
        language.SelectedIndex = CultureInfo.CurrentUICulture.TwoLetterISOLanguageName == "zh" ? 1 : 0;
        primary.Click += async (s,e) => await InstallOrLaunch();
        cancel.Click += (s,e) => Close();
        FormClosing += (s,e) => { if (busy) e.Cancel = true; };
        AcceptButton = primary;
    }

    private string T(string text) { return language.SelectedIndex == 1 ? chinese[text] : text; }
    private void RefreshLabels()
    {
        product.Text = T("ModIsle") + "   /   0.2.1";
        Text = T("ModIsle") + " · " + T("Windows setup");
        heading.Text = T(complete ? "Ready to use" : "Your local AI workspace");
        message.Text = T(complete ? "Open ModIsle from the Start menu, or launch it now." :
                                   "Install for your Windows account. Your models and chats stay in your data folder.");
        primary.Text = T(complete ? "Open ModIsle" : "Install");
        cancel.Text = T(complete ? "Close" : "Cancel");
    }

    private async Task InstallOrLaunch()
    {
        if (complete) { Process.Start(Executable); Close(); return; }
        busy = true;
        primary.Enabled = cancel.Enabled = language.Enabled = false;
        primary.Text = T("Installing…");
        progress.Style = ProgressBarStyle.Marquee;
        progress.Visible = true;
        try
        {
            int code = await Task.Run((Func<int>)Install);
            if (code != 0 && code != 3010) throw new InvalidOperationException(T("Windows Installer returned code ") + code);
            complete = true;
            RefreshLabels();
            if (code == 3010) message.Text = T("Restart Windows to finish setup.");
        }
        catch (Exception ex) { RefreshLabels(); MessageBox.Show(this,ex.Message,T("Setup failed")); }
        finally { busy = false; progress.Visible = false; primary.Enabled = cancel.Enabled = language.Enabled = true; }
    }

    private static int Install()
    {
        string scratch = Path.Combine(Path.GetTempPath(), "ModIsle-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(scratch);
        string payload = Path.Combine(scratch, "ModIsle.msi");
        try
        {
            using (var data = Assembly.GetExecutingAssembly().GetManifestResourceStream("installer.msi"))
            using (var file = new FileStream(payload, FileMode.CreateNew, FileAccess.Write))
                data.CopyTo(file);
            var system = Environment.GetFolderPath(Environment.SpecialFolder.System);
            var options = new ProcessStartInfo(Path.Combine(system,"msiexec.exe"), "/i \"" + payload + "\" /qn /norestart");
            options.UseShellExecute = false;
            using (var process = Process.Start(options)) { process.WaitForExit(); return process.ExitCode; }
        }
        finally { File.Delete(payload); Directory.Delete(scratch); }
    }

    [STAThread]
    private static int Main(string[] args)
    {
        if (args.Length == 1 && args[0] == "--quiet") { try { return Install(); } catch { return 1603; } }
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new Setup());
        return 0;
    }
}
