using UnityEditor;
using UnityEngine;

// Unity resets baked lightmaps to BC6H on every bake, and BC6H tints dim edges purple and green.
[InitializeOnLoad]
public static class LightmapFormat
{
    static LightmapFormat()
    {
        Lightmapping.bakeCompleted += Apply;
    }

    private static void Apply()
    {
        foreach (LightmapData map in LightmapSettings.lightmaps)
        {
            var importer = AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(map.lightmapColor)) as TextureImporter;
            if (importer == null) continue;
            TextureImporterPlatformSettings pc = importer.GetPlatformTextureSettings("Standalone");
            pc.overridden = true;
            pc.format = TextureImporterFormat.RGB9E5;
            importer.SetPlatformTextureSettings(pc);
            importer.SaveAndReimport();
        }
    }
}
