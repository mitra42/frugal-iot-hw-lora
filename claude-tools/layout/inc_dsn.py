"""KiCad python: export the project board to out/board.dsn for routing (no other change)."""
import glob, os, pcbnew
PRJ = glob.glob('../../frugal_iot_v0*')[0]
b = pcbnew.LoadBoard(f'{PRJ}/{os.path.basename(PRJ)}.kicad_pcb')
print('dsn', pcbnew.ExportSpecctraDSN(b, 'out/board.dsn'))
