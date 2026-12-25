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
            var deck = root.transform.Find("Car3/Deck Audio");
            if (deck) Bind(deck);
        }
    }

    internal static void Bind(Transform deck, bool suspendedOpen = false)
    {
        foreach (var source in deck.GetComponentsInChildren<AudioSource>(true))
        {
            if (source.clip) continue;
            string clip = suspendedOpen && source.name == "Open" ? "OpenHanging" : source.name;
            string path = "Assets/DeckAudioLocal/" + clip + ".wav";
            source.clip = AssetDatabase.LoadAssetAtPath<AudioClip>(path);
            if (!source.clip) Debug.LogWarning("Missing local deck audio: " + path);
        }
    }
}
