using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Globalization;
using System.IO;
using Microsoft.Win32;
using System.Reflection;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;

[assembly: AssemblyTitle("Archetypes Setup")]
[assembly: AssemblyProduct("Archetypes")]
[assembly: AssemblyCompany("ArcadiaE")]
[assembly: AssemblyDescription("Archetypes for Windows")]


internal sealed class Setup : Form
{
    private readonly Dictionary<string,string> chinese;
    private readonly Label product = new Label();
    private readonly ComboBox language = new ComboBox();
    private readonly Label heading = new Label(), message = new Label();
    private readonly Button primary = new Button(), cancel = new Button();
    private readonly ProgressBar progress = new ProgressBar();
    private bool busy, complete;
    private readonly Label folderLabel = new Label();
    private readonly TextBox folderBox = new TextBox();
    private readonly Button browse = new Button();
    private readonly string registered = RegisteredFolder();
    private readonly Label finalLabel = new Label();
    private readonly TextBox finalBox = new TextBox();
    private string installedPath;

    private static bool HasApplication(string folder)
    {
        return File.Exists(Path.Combine(folder, "Archetypes.exe")) || File.Exists(Path.Combine(folder, "ModIsle.exe"));
    }

    private static string RegisteredFolder()
    {
        using (var products = Registry.CurrentUser.OpenSubKey(@"Software\Microsoft\Windows\CurrentVersion\Uninstall"))
        {
            if (products != null) foreach (string name in products.GetSubKeyNames())
                using (var productKey = products.OpenSubKey(name))
                {
                    var nameInWindows = productKey == null ? null : productKey.GetValue("DisplayName") as string;
                    if (nameInWindows != "Archetypes" && nameInWindows != "ModIsle") continue;
                    var path = productKey.GetValue("InstallLocation") as string;
                    if (!String.IsNullOrEmpty(path) && HasApplication(path)) return path;
                }
        }
        return null;
    }

    private static string DefaultFolder(string registered)
    {
        return registered ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), @"Programs\Archetypes");
    }

    private void BrowseFolder()
    {
        using (var dialog = new FolderBrowserDialog { Description = T("Select a drive, parent folder or existing installation."), SelectedPath = folderBox.Text })
            if (dialog.ShowDialog(this) == DialogResult.OK) folderBox.Text = dialog.SelectedPath;
    }

    private Setup()
    {
        using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("setup.zh.json"))
        using (var reader = new StreamReader(stream))
            chinese = new JavaScriptSerializer().Deserialize<Dictionary<string,string>>(reader.ReadToEnd());
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        AutoScaleMode = AutoScaleMode.Dpi;
        ClientSize = new Size(590, 430);
        StartPosition = FormStartPosition.CenterScreen;
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        Font = new Font("Segoe UI", 10);
        BackColor = Color.FromArgb(23,29,45);
        ForeColor = Color.White;
        product.ForeColor = Color.FromArgb(153,228,212);
        product.AutoSize = true;
        product.Location = new Point(26,24);
        language.SetBounds(410,18,150,32);
        language.DropDownStyle = ComboBoxStyle.DropDownList;
        language.Items.AddRange(new object[] {"English",chinese["Simplified Chinese"]});
        heading.Font = new Font(Font.FontFamily,22,FontStyle.Bold);
        heading.SetBounds(26,73,500,50);
        message.SetBounds(28,135,532,52);
        folderLabel.SetBounds(28,192,520,23);
        folderBox.SetBounds(28,220,425,32);
        folderBox.Text = DefaultFolder(registered);
        finalLabel.SetBounds(28,255,532,22);
        finalBox.SetBounds(28,279,532,30);
        finalBox.ReadOnly = true;
        folderBox.TextChanged += (s,e) => RefreshPreview();
        browse.SetBounds(460,216,100,36);
        browse.BackColor = Color.WhiteSmoke;
        browse.FlatStyle = FlatStyle.Flat;
        browse.ForeColor = Color.FromArgb(23,29,45);
        browse.Click += (s,e) => BrowseFolder();
        progress.SetBounds(28,333,532,6);
        progress.Visible = false;
        primary.SetBounds(368,364,192,42);
        cancel.SetBounds(250,364,108,42);
        primary.BackColor = Color.FromArgb(184,174,255);
        primary.ForeColor = cancel.ForeColor = Color.FromArgb(23,29,45);
        cancel.BackColor = Color.WhiteSmoke;
        primary.FlatStyle = cancel.FlatStyle = FlatStyle.Flat;
        Controls.AddRange(new Control[] {product,language,heading,message,folderLabel,folderBox,browse,finalLabel,finalBox,progress,primary,cancel});
        language.SelectedIndexChanged += (s,e) => RefreshLabels();
        language.SelectedIndex = CultureInfo.CurrentUICulture.TwoLetterISOLanguageName == "zh" ? 1 : 0;
        primary.Click += async (s,e) => await InstallOrLaunch();
        cancel.Click += (s,e) => Close();
        FormClosing += (s,e) => { if (busy) e.Cancel = true; };
        AcceptButton = primary;
    }

    private string T(string text) { return language.SelectedIndex == 1 && chinese.ContainsKey(text) ? chinese[text] : text; }
    private void RefreshLabels()
    {
        product.Text = T("Archetypes") + "   /   " + Assembly.GetExecutingAssembly().GetName().Version.ToString(3);
        Text = T("Archetypes") + " · " + T("Windows setup");
        folderLabel.Text = T("Select a drive, parent folder or existing installation.");
        finalLabel.Text = T("Final installation folder");
        RefreshPreview();
        browse.Text = T("Browse…");
        heading.Text = T(complete ? "Ready to use" : "Your local AI workspace");
        message.Text = T(complete ? "Open Archetypes from the Start menu, or launch it now." :
                                   "Install for your Windows account. Your models and chats stay in your data folder.");
        primary.Text = T(complete ? "Open Archetypes" : "Install");
        cancel.Text = T(complete ? "Close" : "Cancel");
    }

    private async Task InstallOrLaunch()
    {
        if (complete)
        {
            try
            {
                var start = new ProcessStartInfo(Path.Combine(installedPath,"Archetypes.exe"));
                start.UseShellExecute = false;
                start.WorkingDirectory = installedPath;
                Process.Start(start);
                Close();
            }
            catch (Exception ex) { MessageBox.Show(this,ex.Message,Text); }
            return;
        }
        busy = true;
        primary.Enabled = cancel.Enabled = language.Enabled = browse.Enabled = folderBox.Enabled = false;
        primary.Text = T("Installing…");
        progress.Style = ProgressBarStyle.Marquee;
        progress.Visible = true;
        try
        {
            string target = ResolveFolder(folderBox.Text, registered);
            int code = await Task.Run(() => Install(target, registered));
            installedPath = target;
            if (code != 0 && code != 3010) throw new InvalidOperationException(T("Windows Installer returned code ") + code);
            complete = true;
            RefreshLabels();
            if (code == 3010) message.Text = T("Restart Windows to finish setup.");
        }
        catch (Exception ex) { RefreshLabels(); MessageBox.Show(this,T(ex.Message),T("Setup failed")); }
        finally { busy = false; progress.Visible = false; primary.Enabled = cancel.Enabled = language.Enabled = true; folderBox.Enabled = browse.Enabled = !complete; }
    }

    private void RefreshPreview()
    {
        try { finalBox.Text = ResolveFolder(folderBox.Text, registered); }
        catch (Exception ex) { finalBox.Text = T(ex.Message); }
    }

    private static bool IsInstallation(string path, string registered)
    {
        if (!HasApplication(path)) return false;
        return (registered != null && String.Equals(path,
            Path.GetFullPath(registered).TrimEnd('\\'), StringComparison.OrdinalIgnoreCase))
            || File.Exists(Path.Combine(path, "files.sha256"));
    }

    private static string ResolveFolder(string value, string registered)
    {
        string path = (value ?? "").Trim();
        if (path.Length < 3 || !Char.IsLetter(path[0]) || path[1] != ':' ||
            (path[2] != '\\' && path[2] != '/') || path.Contains("\""))
            throw new ArgumentException("Enter an absolute path on a local drive.");
        string full = Path.GetFullPath(path);
        string root = Path.GetPathRoot(full);
        path = full.TrimEnd('\\');
        if (String.Equals(path, root.TrimEnd('\\'), StringComparison.OrdinalIgnoreCase))
            return Path.Combine(root, "Archetypes");
        if (String.Equals(Path.GetFileName(path), "Archetypes", StringComparison.OrdinalIgnoreCase)
            || IsInstallation(path, registered)) return path;
        return Path.Combine(path, "Archetypes");
    }

    private static void PrepareFolder(string folder, string registered)
    {
        if (File.Exists(folder))
            throw new IOException("A file occupies the installation path.");
        if (Directory.Exists(folder) && !IsInstallation(folder, registered))
            using (var entries = Directory.EnumerateFileSystemEntries(folder).GetEnumerator())
                if (entries.MoveNext())
                    throw new IOException("The destination contains other files. Choose another location.");
        Directory.CreateDirectory(folder);
    }

    private static int Install(string folder, string registered)
    {
        PrepareFolder(folder, registered);
        string scratch = Path.Combine(Path.GetTempPath(), "Archetypes-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(scratch);
        string payload = Path.Combine(scratch, "Archetypes.msi");
        try
        {
            using (var data = Assembly.GetExecutingAssembly().GetManifestResourceStream("installer.msi"))
            using (var file = new FileStream(payload, FileMode.CreateNew, FileAccess.Write))
                data.CopyTo(file);
            var system = Environment.GetFolderPath(Environment.SpecialFolder.System);
            var options = new ProcessStartInfo(Path.Combine(system,"msiexec.exe"), "/i \"" + payload + "\" /qn /norestart INSTALLDIR=\"" + folder + "\"");
            options.UseShellExecute = false;
            using (var process = Process.Start(options))
            {
                process.WaitForExit();
                if ((process.ExitCode == 0 || process.ExitCode == 3010) && !File.Exists(Path.Combine(folder,"Archetypes.exe")))
                    throw new IOException("Windows kept the existing installation location. Uninstall Archetypes before changing the location of the same version.");
                return process.ExitCode;
            }
        }
        finally { File.Delete(payload); Directory.Delete(scratch); }
    }

    [STAThread]
    private static int Main(string[] args)
    {
        if (args.Length > 0 && args[0] == "--quiet")
        {
            if (args.Length != 1 && (args.Length != 3 || args[1] != "--install-dir")) return 87;
            try
            {
                string existing = RegisteredFolder();
                string input = args.Length == 3 ? args[2] : DefaultFolder(existing);
                return Install(ResolveFolder(input, existing), existing);
            }
            catch { return 1603; }
        }
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new Setup());
        return 0;
    }
}
