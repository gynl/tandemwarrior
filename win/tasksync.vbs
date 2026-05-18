Dim shell
Set Shell = CreateObject("WScript.Shell")
Shell.Run "wsl task sync", 0, True
Shell.Run "wsl bash -lc $HOME/tasking/scripts/twsync", 0, False
