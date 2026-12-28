// Save Fuga - Copyright (C) 2026 JeisonCadenaC. GPL v3 con los términos adicionales de NOTICE.
// Abre Save Fuga con el Python que va en su carpeta.
using System;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Windows.Forms;
[assembly: AssemblyTitle("Save Fuga")]
[assembly: AssemblyDescription("Pasa partidas de GTA VI entre el PC y la PS5. Based on Save Garage by NotHGM.")]
[assembly: AssemblyCompany("JeisonCadenaC")]
[assembly: AssemblyCopyright("Copyright (C) 2026 JeisonCadenaC. GPL v3")]
[assembly: AssemblyVersion("1.1.0.0")]
static class Lanzador {
    [STAThread]
    static void Main() {
        bool es = CultureInfo.CurrentUICulture.TwoLetterISOLanguageName == "es";
        string aqui = AppDomain.CurrentDomain.BaseDirectory;
        string python = Path.Combine(aqui, "python", "pythonw.exe"), app = Path.Combine(aqui, "programa", "app.py");
        if (!File.Exists(python) || !File.Exists(app)) {
            MessageBox.Show(es ? "Faltan archivos del programa.\n\nEste .exe tiene que estar junto a las carpetas «python» y «programa»."
                               : "Some program files are missing.\n\nThis .exe has to stay next to the “python” and “programa” folders.", "Save Fuga", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return;
        }
        try {
            Process.Start(new ProcessStartInfo(python, "-E -s -X utf8 \"" + app + "\"") { UseShellExecute = false, WorkingDirectory = aqui });
        } catch (Exception e) {
            MessageBox.Show((es ? "No se ha podido abrir.\n\n" : "It couldn’t be opened.\n\n") + e.Message, "Save Fuga", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }
}
