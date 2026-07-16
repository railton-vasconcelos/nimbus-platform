package com.nimbus.app;

import android.os.Bundle;
import android.webkit.CookieManager;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        // Garante que cookies são aceitos e persistidos
        CookieManager cookieManager = CookieManager.getInstance();
        cookieManager.setAcceptCookie(true);
        cookieManager.setAcceptThirdPartyCookies(this.getBridge().getWebView(), true);
    }

    @Override
    protected void onPause() {
        super.onPause();
        // Força persistência dos cookies em disco antes do Android matar o processo
        CookieManager.getInstance().flush();
    }
}
