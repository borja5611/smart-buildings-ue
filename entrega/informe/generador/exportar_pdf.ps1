# Exporta el informe de Word a PDF y actualiza el índice.
# Uso: powershell -ExecutionPolicy Bypass -File exportar_pdf.ps1 -Docx <ruta.docx> -Pdf <ruta.pdf>
param(
    [Parameter(Mandatory = $true)][string]$Docx,
    [Parameter(Mandatory = $true)][string]$Pdf
)
$ErrorActionPreference = "Stop"
$Docx = (Resolve-Path $Docx).Path
$Pdf = [System.IO.Path]::GetFullPath($Pdf)
$raiz = Split-Path (Split-Path (Split-Path $PSScriptRoot))
$planb = Join-Path $raiz "entrega\planb"
New-Item -ItemType Directory -Force $planb | Out-Null

$word = $null
try { $word = New-Object -ComObject Word.Application } catch { $word = $null }

if ($null -ne $word) {
    $doc = $null
    try {
        $word.Visible = $false
        $word.DisplayAlerts = 0
        $doc = $word.Documents.Open($Docx, $false, $false, $false)
        foreach ($indice in $doc.TablesOfContents) { $indice.Update() }
        $doc.Fields.Update() | Out-Null
        foreach ($indice in $doc.TablesOfContents) { $indice.UpdatePageNumbers() }
        $doc.Save()
        $doc.ExportAsFixedFormat($Pdf, 17)
        $paginas = $doc.ComputeStatistics(2)
        Set-Content -Path (Join-Path $planb "paginas.txt") -Value $paginas -Encoding utf8
        Write-Output "PDF: $Pdf ($paginas páginas, exportado con Word)"
    }
    finally {
        if ($null -ne $doc) { $doc.Close(0) }
        $word.Quit()                       # solo se cierra el Word que ha abierto este script
        [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
    }
    exit 0
}

$libre = "C:\Program Files\LibreOffice\program\soffice.exe"
if (Test-Path $libre) {
    & $libre --headless --convert-to pdf --outdir (Split-Path $Pdf) $Docx | Out-Null
    $generado = Join-Path (Split-Path $Pdf) ([System.IO.Path]::GetFileNameWithoutExtension($Docx) + ".pdf")
    if ($generado -ne $Pdf) { Move-Item -Force $generado $Pdf }
    Write-Output "PDF: $Pdf (exportado con LibreOffice; el índice no se actualiza solo: revísalo)"
    exit 0
}

$pasos = @"
# Pendiente: exportar el informe a PDF a mano

En este equipo no hay Word ni LibreOffice. Pasos:

1. Abre ``$Docx`` en Word.
2. Haz clic en el índice y pulsa F9 (Actualizar toda la tabla).
3. Archivo > Guardar como > PDF, con el nombre ``$Pdf``.
"@
Add-Content -Path (Join-Path $planb "PENDIENTE_MANUAL.md") -Value $pasos -Encoding utf8
Write-Output "No hay Word ni LibreOffice: pasos en entrega\planb\PENDIENTE_MANUAL.md"
exit 2
