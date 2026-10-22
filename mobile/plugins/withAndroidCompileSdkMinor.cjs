const { withProjectBuildGradle } = require("expo/config-plugins");
const marker = "// SecurityLearning: Android 37.0 minor API";
// SDK 37 is published as android-37.0. Keep the template's compileSdk 37,
// and set its missing minor component through AGP's final DSL callback.
// Applies to the app and every autolinked Android library without editing npm.
module.exports = config => withProjectBuildGradle(config, mod => {
  if (mod.modResults.language !== "groovy") throw new Error("Expected Expo Groovy Android template");
  if (!mod.modResults.contents.includes(marker)) mod.modResults.contents += `
${marker}
subprojects { androidProject ->
    ["com.android.application", "com.android.library"].each { pluginId ->
        androidProject.plugins.withId(pluginId) {
            androidProject.extensions.getByName("androidComponents").finalizeDsl { androidDsl ->
                if (androidDsl.compileSdk == 37) {
                    androidDsl.compileSdkMinor = 0
                }
            }
        }
    }
}
`;
  return mod;
});
