Dim shell
Set Shell = CreateObject("WScript.Shell")
Shell.Run "wsl task sync", 0, True
Shell.Run "wsl bash -lc /home/gnl/tasking/scripts/twsync", 0, False
