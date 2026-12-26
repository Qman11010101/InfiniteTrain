using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.SceneManagement;

public sealed class DeckClipBinding : IProcessSceneWithReport
{
    public int callbackOrder => -100;

    public void OnProcessScene(Scene scene, BuildReport report)
    {
        foreach (var root in scene.GetRootGameObjects())
        {
            if (root.name != "Train") continue;
            foreach (string path in new[] {"Car3/Deck Audio", "Car1/Crew Doors"})
            {
                var sources = root.transform.Find(path);
                if (sources) Bind(sources);
            }
        }
    }

    internal static void Bind(Transform parent)
    {
        foreach (var source in parent.GetComponentsInChildren<AudioSource>(true))
        {
            if (source.clip) continue;
            string path = "Assets/DeckAudioLocal/" + source.name + ".wav";
            source.clip = AssetDatabase.LoadAssetAtPath<AudioClip>(path);
            if (!source.clip) Debug.LogWarning("Missing local deck audio: " + path);
        }
    }
}
