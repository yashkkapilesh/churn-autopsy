# Record the README demo GIF with vhs (https://github.com/charmbracelet/vhs):
#   vhs docs/demo.tape
Output docs/demo.gif
Set FontSize 16
Set Width 1200
Set Height 640
Set Theme "Catppuccin Mocha"

Type "churn-autopsy demo"
Sleep 400ms
Enter
Sleep 3s
Type "churn-autopsy demo -o demo-output/ --format md | head -20"
Sleep 400ms
Enter
Sleep 4s
