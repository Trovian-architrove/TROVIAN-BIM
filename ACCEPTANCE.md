# Host acceptance record · RC1

Record tester, Revit build, pyRevit build, engine and date. All items below are pending. Use a detached test file. Inspect each output and undo each model change. Verify that cancelling a batch leaves no partial changes.

- [ ] Close Revit. Install over a disposable copy of the old extension. Confirm the backup exists outside Extensions. Start Revit, verify four panels, 21 buttons, dark and light icons and no startup errors.
- [ ] Set 900,500,1200 and restart. Reopen Settings and verify persistence.
- [ ] Run the six Project2 checks in README. On four rectangular walls plus one internal partition test Plan Dims. Check offsets, face references, totals, direction and repeated-run protection. Move a wall and verify dimensions update.
- [ ] Place three parallel grids and an offset column. Verify centre dimensions. Select two openings and one perpendicular wall. Check the centre chain against manual dimensions.
- [ ] Two enclosed rooms, one tagged. Expect one added tag and none on a second run. Mark two doors D-001 and D-002. Test an occupied number on an unrelated door.
- [ ] Create three sheets with a loaded title block. Renumber in a fresh range. Confirm duplicates stop. Place matching small views. Check bounds and title clearance. Test oversized view rejection.
- [ ] Place a compatible switchboard on a level above ground. Verify 1200 mm relative height and wall side. Connect test devices in Revit. Compare notes with circuit numbers.
- [ ] Compare text key, register and schedule counts for the same category and phase. Add an instance. Only the native schedule should update automatically.
- [ ] Compare Health with Revit warnings, a coincident pair, an unused type, unplaced printable view and a material takeoff. Record discrepancies. Batch-edit Comments on two test elements, undo and verify both original values.
- [ ] Run Issue Review with at least one room and one revised sheet. Verify exported HTML and both CSV files. Test installer rollback by restoring the backup after closing Revit.
