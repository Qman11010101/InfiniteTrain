using UdonSharp;
using UnityEditor;

public static partial class DeckAudioBuilder
{
    const string Script = "Assets/InfiniteTrain/Scripts/DeckAudio";
    public static void Compile()
    {
        if (!AssetDatabase.LoadAssetAtPath<UdonSharpProgramAsset>(Script + ".asset"))
        {
            var program = UnityEngine.ScriptableObject.CreateInstance<UdonSharpProgramAsset>();
            program.sourceCsScript = AssetDatabase.LoadAssetAtPath<MonoScript>(Script + ".cs");
            AssetDatabase.CreateAsset(program, Script + ".asset");
            AssetDatabase.SaveAssets();
        }
        UdonSharp.Compiler.UdonSharpCompilerV1.CompileSync();
        AssetDatabase.SaveAssets();
    }
}
