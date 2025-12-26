{ pkgs ? import <nixpkgs> {} }:

pkgs.mkShell {
  buildInputs = with pkgs; [
    # Python and pip
    python311
    python311Packages.pip
    python311Packages.virtualenv
    
    # Playwright dependencies
    python311Packages.playwright
    
    # System browsers - Chromium works more reliably in Nix
    chromium
    
    # Firefox and dependencies (with proper NSS version)
    firefox-unwrapped
    nss_latest
    
    # Additional libraries that Playwright needs
    alsa-lib
    at-spi2-atk
    at-spi2-core
    atk
    cairo
    cups
    dbus
    expat
    gdk-pixbuf
    glib
    gtk3
    libdrm
    libxkbcommon
    mesa
    nspr
    nss_latest
    pango
    xorg.libX11
    xorg.libXcomposite
    xorg.libXdamage
    xorg.libXext
    xorg.libXfixes
    xorg.libXrandr
    xorg.libxcb
    
    # Wayland support for Hyprland
    wayland
    
    # Additional utilities
    wget
    curl
  ];

  shellHook = ''
    echo "🚀 Playwright Development Environment"
    echo "======================================"
    echo ""
    
    # Create virtual environment if it doesn't exist
    if [ ! -d "venv" ]; then
      echo "📦 Creating Python virtual environment..."
      python -m venv venv
    fi
    
    # Activate virtual environment
    source venv/bin/activate
    
    # Upgrade pip
    pip install --upgrade pip > /dev/null 2>&1
    
    # Install Python packages
    echo "📚 Installing Python packages..."
    pip install playwright > /dev/null 2>&1
    
    # Create local browsers directory
    mkdir -p .playwright-browsers
    
    # Set environment variables for Playwright to use system browsers
    export PLAYWRIGHT_BROWSERS_PATH="$PWD/.playwright-browsers"
    export PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=0
    
    # Point to system Chromium
    export PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH="${pkgs.chromium}/bin/chromium"
    
    # Point to system Firefox
    export PLAYWRIGHT_FIREFOX_EXECUTABLE_PATH="${pkgs.firefox}/bin/firefox"
    
    # Wayland support for Hyprland
    export MOZ_ENABLE_WAYLAND=1
    export GDK_BACKEND=wayland
    export QT_QPA_PLATFORM=wayland
    
    # Disable sandboxing issues in Nix
    export CHROMIUM_FLAGS="--no-sandbox --disable-setuid-sandbox"
    
    echo ""
    echo "✅ Environment ready!"
    echo ""
    echo "System Chromium: ${pkgs.chromium}/bin/chromium"
    echo "System Firefox: ${pkgs.firefox}/bin/firefox"
    echo ""
    echo "Available commands:"
    echo "  python script.py     - Run the scraper"
    echo "  deactivate          - Exit the environment"
    echo ""
  '';

  # Set library path for runtime dependencies
  LD_LIBRARY_PATH = pkgs.lib.makeLibraryPath [
    pkgs.alsa-lib
    pkgs.at-spi2-atk
    pkgs.at-spi2-core
    pkgs.atk
    pkgs.cairo
    pkgs.cups
    pkgs.dbus
    pkgs.expat
    pkgs.gdk-pixbuf
    pkgs.glib
    pkgs.gtk3
    pkgs.libdrm
    pkgs.libxkbcommon
    pkgs.mesa
    pkgs.nspr
    pkgs.nss
    pkgs.pango
    pkgs.xorg.libX11
    pkgs.xorg.libXcomposite
    pkgs.xorg.libXdamage
    pkgs.xorg.libXext
    pkgs.xorg.libXfixes
    pkgs.xorg.libXrandr
    pkgs.xorg.libxcb
    pkgs.wayland
  ];
}