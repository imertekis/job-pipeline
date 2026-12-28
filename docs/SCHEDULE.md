# Running `jp daily` every morning

Needed from T19 on. Use one computer only: the database lives on it. Both ways below catch up if the
computer was off at 08:40. Change the folder if yours is not `~/projects/job-pipeline`.

## Ubuntu: a systemd user timer

`~/.config/systemd/user/job-pipeline.service`

```ini
[Unit]
Description=job-pipeline, daily run

[Service]
Type=oneshot
WorkingDirectory=%h/projects/job-pipeline
ExecStart=%h/.local/bin/uv run --no-sync jp daily
```

`~/.config/systemd/user/job-pipeline.timer`

```ini
[Unit]
Description=job-pipeline, every morning

[Timer]
OnCalendar=*-*-* 08:40
Persistent=true

[Install]
WantedBy=timers.target
```

```bash
systemctl --user daemon-reload
systemctl --user enable --now job-pipeline.timer
systemctl --user start job-pipeline.service     # try it now
systemctl --user list-timers job-pipeline.timer
journalctl --user -u job-pipeline -n 50
```

It runs while you are logged in. If `which uv` prints another path, put that one in `ExecStart`.

## Windows 11: Task Scheduler

In PowerShell:

```powershell
$repo = "$HOME\projects\job-pipeline"
$action = New-ScheduledTaskAction -Execute (Get-Command uv).Source -Argument "run --no-sync jp daily" -WorkingDirectory $repo
$trigger = New-ScheduledTaskTrigger -Daily -At 08:40
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 1)
Register-ScheduledTask -TaskName "job-pipeline" -Action $action -Trigger $trigger -Settings $settings

Start-ScheduledTask -TaskName "job-pipeline"    # try it now
Get-ScheduledTaskInfo -TaskName "job-pipeline"  # LastTaskResult 0 means it went well
```

A window opens for as long as it runs. To remove it: `Unregister-ScheduledTask -TaskName "job-pipeline"`.
