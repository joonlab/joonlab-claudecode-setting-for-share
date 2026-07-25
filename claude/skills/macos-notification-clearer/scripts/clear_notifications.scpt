-- macOS Notification Center Clearer
-- Clears all notifications from the Notification Center

on run
    set result to ""

    tell application "System Events"
        -- Check if Notification Center window is already open
        tell process "NotificationCenter"
            set windowNames to name of every window
            set ncOpen to false
            repeat with wName in windowNames
                if wName is "Notification Center" then
                    set ncOpen to true
                    exit repeat
                end if
            end repeat
        end tell

        -- Open Notification Center if not already open
        if not ncOpen then
            -- Click on the clock/date area in menu bar to open Notification Center
            tell process "ControlCenter"
                set menuBarItems to every menu bar item of menu bar 1
                repeat with item_ in menuBarItems
                    try
                        set itemDesc to description of item_
                        if itemDesc contains "시계" or itemDesc contains "Clock" or itemDesc contains "날짜" or itemDesc contains "Date" then
                            click item_
                            exit repeat
                        end if
                    end try
                end repeat
            end tell
            delay 0.5
        end if

        -- Now clear notifications
        tell process "NotificationCenter"
            try
                tell window "Notification Center"
                    set scrollArea to scroll area 1 of group 1 of group 1

                    -- Get notification groups (group 1 of scrollArea contains notifications)
                    -- Important: Only click buttons in notification groups, not widget groups
                    set notifContainer to group 1 of scrollArea
                    set allGroups to every group of notifContainer

                    set clearedCount to 0
                    repeat with g in allGroups
                        try
                            -- Click the dismiss/close button (button 1) of each notification group
                            click button 1 of g
                            set clearedCount to clearedCount + 1
                            delay 0.15
                        on error
                            -- Skip if no button found (might be a widget or empty group)
                        end try
                    end repeat

                    -- Do NOT click buttons outside notifContainer to avoid widget interaction

                    set result to "Cleared " & clearedCount & " notification(s)"
                end tell
            on error errMsg
                set result to "Error: " & errMsg
            end try
        end tell
    end tell

    return result
end run
