# This script is the installation script of dlfetch
dir=$(pwd)
cd "$HOME" || exit 1
if [ -d "$HOME/dlfetch/.git" ]; then
  echo "Updating the existing installation..."
  git -C "$HOME/dlfetch" pull --ff-only || exit 1
else
  echo "Cloning the repository..."
  git clone https://github.com/huangdihd/dlfetch "$HOME/dlfetch" || exit 1
fi
cd "$HOME/dlfetch" || exit 1
echo "Creating virtual environment..."
python3 -m venv ./.venv || exit 1
echo "Installing dependencies..."
./.venv/bin/python3 -m pip install -r ./requirements.txt || exit 1
# Remove an old shell function (older versions activated the venv and used the
# read-only zsh variable "status", which left the venv active after an error).
if [ -f "$HOME/.zshrc" ]; then
  sed -i.bak '/# DLFetch start/,/# DLFetch end/d' "$HOME/.zshrc" && rm -f "$HOME/.zshrc.bak"
fi
cat << EOF >> "$HOME/.zshrc"
# DLFetch start
dlfetch() {
  "$HOME/dlfetch/.venv/bin/python3" "$HOME/dlfetch/main.py" "\$@"
}
# DLFetch end
EOF
echo "Installation finished!"
echo "Reopen the terminal and use command \"dlfetch\" to enjoy it!"
echo "On first run you will be asked for your username and password,"
echo "which will be stored securely in the system keyring."
cd "$dir" || exit
