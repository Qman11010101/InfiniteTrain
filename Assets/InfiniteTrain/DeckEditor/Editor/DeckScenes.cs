using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UdonSharpEditor;
using VRC.SDK3.Components;

public static partial class DeckAudioBuilder
{
    const string Folder = "Assets/DeckAudioLocal/";

    static AudioSource Source(DeckAudio deck, string clip, float y = 0, float z = 0)
    {
        var obj = new GameObject(clip);
        obj.transform.SetParent(deck.transform, false);
        obj.transform.localPosition = new Vector3(0, y, z);
        var audio = obj.AddComponent<AudioSource>();
        audio.clip = AssetDatabase.LoadAssetAtPath<AudioClip>(Folder + clip + ".wav");
        if (!audio.clip) throw new System.IO.FileNotFoundException(clip);
        audio.loop = clip != "Latch";
        audio.playOnAwake = false;
        audio.volume = 0;
        audio.dopplerLevel = 0;
        audio.spatialBlend = y == 0 ? 0 : 1;
        var spatial = obj.AddComponent<VRCSpatialAudioSource>();
        spatial.EnableSpatialization = y != 0;
        spatial.Gain = 0;
        spatial.Near = 14;
        spatial.Far = 100;
        return audio;
    }

    [MenuItem("InfiniteTrain/Build local deck audio scenes")]
    public static void Build()
    {
        if (!AssetDatabase.LoadAssetAtPath<AudioClip>(Folder + "Body.wav"))
            throw new System.IO.FileNotFoundException("Run tools/deck_audio/render.py first.");
        if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
        foreach (var route in new[] {"StOaRideTest", "StOahRideTest", "StMtRideTest"})
            MakeScene(route);
        EditorSceneManager.OpenScene(Folder + "StOaRideTest.unity");
    }

    static void MakeScene(string route)
    {
        var scene = EditorSceneManager.OpenScene("Assets/Scenes/" + route + ".unity");
        var moving = GameObject.Find("Moving").transform;
        GameObject.Find("Board").SetActive(false);
        var spawn = GameObject.Find("Spawn").transform;
        var home = EditorSceneManager.OpenScene("Assets/Scenes/InfiniteTrain.unity", OpenSceneMode.Additive);
        var train = GameObject.Find("Train");
        SceneManager.MoveGameObjectToScene(train, scene);
        EditorSceneManager.CloseScene(home, true);
        var obj = new GameObject("Deck Audio");
        obj.transform.SetParent(train.transform.Find("Car3"), false);
        obj.transform.localPosition = new Vector3(0, 1.5f, -7.5f);
        spawn.position = obj.transform.position + Vector3.down * 1.4f;
        var deck = obj.AddUdonSharpComponent<DeckAudio>();
        deck.moving = moving;
        deck.body = Source(deck,"Body");
        deck.hum = Source(deck,"Hum");
        deck.floor = Source(deck,"Floor",-2.8f);
        deck.roof = Source(deck,"Roof",4.25f,7.5f);
        deck.pressure = Source(deck,"Pressure");
        deck.walls = Source(deck,"Walls");
        deck.open = Source(deck,"Open");
        deck.distant = Source(deck,"Distant");
        deck.lower = Source(deck,"Lower");
        deck.upper = Source(deck,"Upper");
        deck.latches = new AudioSource[deck.gripZ.Length];
        for (int i = 0; i < deck.gripZ.Length; ++i)
            deck.latches[i] = Source(deck,"Latch",4.25f, deck.gripZ[i] - obj.transform.position.z);

        foreach (Transform marker in moving)
        {
            float z = marker.localPosition.z;
            switch (marker.name)
            {
                case "transition_st_to_oah_50m": deck.suspendedOpen = true; deck.openStart = z; break;
                case "transition_st_to_oa_50m": deck.openStart = z; break;
                case "transition_oah_to_st_50m":
                case "transition_oa_to_st_50m": deck.openEnd = z; break;
                case "transition_st_to_mt_50m": deck.lowerStart = z; break;
                case "transition_mt_to_st_50m": deck.lowerEnd = z; break;
                case "transition_st_to_mth_50m": deck.upperStart = z; break;
                case "transition_mth_to_st_50m": deck.upperEnd = z; break;
            }
        }
        if (deck.openEnd <= 0 && deck.upperEnd <= 0) throw new System.Exception("No route markers");
        UdonSharpEditorUtility.CopyProxyToUdon(deck);
        if (!EditorSceneManager.SaveScene(scene, Folder + route + ".unity", true))
            throw new System.Exception("Could not save preview");
        Debug.Log($"Deck preview {route} at {spawn.position}, ends {deck.openEnd}/{deck.lowerEnd}/{deck.upperEnd}");
    }
}
