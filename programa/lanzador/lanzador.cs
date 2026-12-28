// Save Fuga - Copyright (C) 2026 JeisonCadenaC. GPL v3 con los términos adicionales de NOTICE.
// Abre Save Fuga con el Python que va en su carpeta.
using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Windows.Forms;
[assembly: AssemblyTitle("Save Fuga")]
[assembly: AssemblyDescription("Pasa partidas de GTA VI entre el PC y la PS5. Based on Save Garage by NotHGM.")]
[assembly: AssemblyCompany("JeisonCadenaC")]
[assembly: AssemblyCopyright("Copyright (C) 2026 JeisonCadenaC. GPL v3")]
[assembly: AssemblyVersion("1.0.1.0")]
static class Lanzador {
    [STAThread]
    static void Main() {
        string aqui = AppDomain.CurrentDomain.BaseDirectory;
        string python = Path.Combine(aqui, "python", "pythonw.exe"), app = Path.Combine(aqui, "programa", "app.py");
        if (!File.Exists(python) || !File.Exists(app)) {
            MessageBox.Show("Faltan archivos del programa.\n\nEste .exe tiene que estar junto a las carpetas «python» y «programa».", "Save Fuga", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return;
        }
        try {
            Process.Start(new ProcessStartInfo(python, "-E -s -X utf8 \"" + app + "\"") { UseShellExecute = false, WorkingDirectory = aqui });
        } catch (Exception e) {
            MessageBox.Show("No se ha podido abrir.\n\n" + e.Message, "Save Fuga", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }
}
