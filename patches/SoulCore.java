// SoulCore 0.2.0
package ru.soulsmp.soulcore;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.mojang.brigadier.arguments.StringArgumentType;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.entity.event.v1.ServerPlayerEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.message.v1.ServerMessageEvents;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.network.packet.s2c.play.PlayerListS2CPacket;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.PlayerConfigEntry;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.text.TextColor;
import net.minecraft.util.Identifier;
import net.minecraft.world.World;

import java.io.Reader;
import java.io.Writer;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

import static net.minecraft.server.command.CommandManager.argument;
import static net.minecraft.server.command.CommandManager.literal;

public class SoulCore implements ModInitializer {
    public static final String MOD_ID = "soulcore";
    private static final Gson GSON = new GsonBuilder().setPrettyPrinting().create();
    private static final Path CONFIG = FabricLoader.getInstance().getConfigDir().resolve("soulcore.json");
    private static final RegistryKey<World> UNDEREND_KEY = RegistryKey.of(
            RegistryKeys.WORLD, Identifier.of(MOD_ID, "underend"));
    private static final RegistryKey<World> WORMHOLE_KEY = RegistryKey.of(
            RegistryKeys.WORLD, Identifier.of(MOD_ID, "wormhole"));
    private static final RegistryKey<World> IZNANKA_KEY = RegistryKey.of(
            RegistryKeys.WORLD, Identifier.of(MOD_ID, "iznanka"));
    public static final Settings SETTINGS = loadSettings();

    public static class PrefixData {
        public String text;
        public String color;
        public PrefixData(String text, String color) { this.text = text; this.color = color; }
    }

    public static class Settings {
        public boolean chatMuted = false;
        public Set<String> chatAllowlist = new HashSet<>();
        public String prefixPlayer = "";
        public String prefixText = "[CREATOR] ";
        public String prefixColor = "#B56BFF";
        public Map<String, PrefixData> prefixes = new HashMap<>();
        public Map<String, String> spawnModes = new HashMap<>();
    }

    @Override
    public void onInitialize() {
        normalizeSettings();

        ServerMessageEvents.ALLOW_CHAT_MESSAGE.register((message, sender, params) -> {
            if (!SETTINGS.chatMuted || SETTINGS.chatAllowlist.stream().anyMatch(
                    name -> name.equalsIgnoreCase(sender.getName().getString()))) return true;
            sender.sendMessage(Text.literal("Чат сейчас замучен."));
            return false;
        });

        ServerTickEvents.END_WORLD_TICK.register(world -> {
            RegistryKey<World> current = world.getRegistryKey();
            RegistryKey<World> destination;
            // The fall route is layered below the End: End -> The Other Side
            // (Iznanka) -> UnderEnd -> Wormhole. Wormhole is the final layer.
            if (current.equals(World.END)) {
                destination = IZNANKA_KEY;
            } else if (current.equals(IZNANKA_KEY)) {
                destination = UNDEREND_KEY;
            } else if (current.equals(UNDEREND_KEY)) {
                destination = WORMHOLE_KEY;
            } else {
                return;
            }

            ServerWorld target = world.getServer().getWorld(destination);
            if (target == null) return;
            for (ServerPlayerEntity player : world.getPlayers()) {
                if (player.getY() < -20.0) {
                    player.teleport(target, player.getX(), 80.0, player.getZ(),
                            Set.of(), player.getYaw(), player.getPitch(), false);
                }
            }
        });

        ServerPlayerEvents.AFTER_RESPAWN.register((oldPlayer, newPlayer, alive) -> {
            if (!"underend".equals(SETTINGS.spawnModes.get(newPlayer.getUuidAsString()))) return;
             MinecraftServer server = newPlayer.getCommandSource().getServer();
            if (server == null) return;
            ServerWorld underEnd = server.getWorld(UNDEREND_KEY);
            if (underEnd != null) {
                newPlayer.teleport(underEnd, 0.5, 80.0, 0.5,
                        Set.of(), newPlayer.getYaw(), newPlayer.getPitch(), false);
            }
        });

        CommandRegistrationCallback.EVENT.register((dispatcher, registryAccess, environment) -> {
            dispatcher.register(literal("chatmute").executes(ctx -> {
                if (!isHost(ctx.getSource())) return 0;
                SETTINGS.chatMuted = !SETTINGS.chatMuted;
                saveSettings();
                String state = SETTINGS.chatMuted ? "включён" : "выключен";
                ctx.getSource().sendFeedback(() -> Text.literal("[SoulCore] Мут чата " + state + "."), false);
                return 1;
            }).then(literal("allow")
                    .then(literal("add").then(argument("player", StringArgumentType.word()).executes(ctx -> {
                        if (!isHost(ctx.getSource())) return 0;
                        String name = StringArgumentType.getString(ctx, "player");
                        SETTINGS.chatAllowlist.add(name);
                        saveSettings();
                        ctx.getSource().sendFeedback(() -> Text.literal("[SoulCore] " + name + " может писать при муте."), false);
                        return 1;
                    })))
                    .then(literal("remove").then(argument("player", StringArgumentType.word()).executes(ctx -> {
                        if (!isHost(ctx.getSource())) return 0;
                        String name = StringArgumentType.getString(ctx, "player");
                        SETTINGS.chatAllowlist.removeIf(value -> value.equalsIgnoreCase(name));
                        saveSettings();
                        ctx.getSource().sendFeedback(() -> Text.literal("[SoulCore] " + name + " удалён из исключений."), false);
                        return 1;
                    })))
                    .then(literal("list").executes(ctx -> {
                        if (!isHost(ctx.getSource())) return 0;
                        ctx.getSource().sendFeedback(() -> Text.literal("[SoulCore] Исключения: " + String.join(", ", SETTINGS.chatAllowlist)), false);
                        return 1;
                    }))));

            dispatcher.register(literal("chatunmute").executes(ctx -> {
                if (!isHost(ctx.getSource())) return 0;
                SETTINGS.chatMuted = false;
                saveSettings();
                ctx.getSource().sendFeedback(() -> Text.literal("[SoulCore] Мут чата выключен."), false);
                return 1;
            }));

            dispatcher.register(literal("soulprefix")
                    .then(literal("add").then(argument("nick", StringArgumentType.word())
                            .then(argument("prefix", StringArgumentType.string())
                                    .then(argument("color", StringArgumentType.word()).executes(ctx -> {
                                        if (!isOperator(ctx.getSource())) return 0;
                                        String nick = StringArgumentType.getString(ctx, "nick");
                                        String prefix = StringArgumentType.getString(ctx, "prefix");
                                        String color = StringArgumentType.getString(ctx, "color");
                                        if (!validColor(color)) {
                                            ctx.getSource().sendError(Text.literal("Цвет должен быть в формате #B56BFF"));
                                            return 0;
                                        }
                                        SETTINGS.prefixes.put(key(nick), new PrefixData(prefix, color.toUpperCase()));
                                        saveSettings();
                                        refreshTab(ctx.getSource().getServer());
                                        ctx.getSource().sendFeedback(() -> Text.literal("[SoulCore] Префикс установлен: " + nick), false);
                                        return 1;
                                    })))))
                    .then(literal("clear").then(argument("nick", StringArgumentType.word()).executes(ctx -> {
                        if (!isOperator(ctx.getSource())) return 0;
                        String nick = StringArgumentType.getString(ctx, "nick");
                        SETTINGS.prefixes.remove(key(nick));
                        if (SETTINGS.prefixPlayer.equalsIgnoreCase(nick)) SETTINGS.prefixPlayer = "";
                        saveSettings();
                        refreshTab(ctx.getSource().getServer());
                        ctx.getSource().sendFeedback(() -> Text.literal("[SoulCore] Префикс удалён: " + nick), false);
                        return 1;
                    })))
                    .then(literal("text").then(argument("text", StringArgumentType.greedyString()).executes(ctx -> {
                        if (!isOperator(ctx.getSource())) return 0;
                        SETTINGS.prefixText = StringArgumentType.getString(ctx, "text");
                        saveSettings();
                        refreshTab(ctx.getSource().getServer());
                        ctx.getSource().sendFeedback(() -> Text.literal("[SoulCore] Стандартный префикс обновлён."), false);
                        return 1;
                    })))
                    .then(literal("color").then(argument("color", StringArgumentType.word()).executes(ctx -> {
                        if (!isOperator(ctx.getSource())) return 0;
                        String color = StringArgumentType.getString(ctx, "color");
                        if (!validColor(color)) {
                            ctx.getSource().sendError(Text.literal("Цвет должен быть в формате #B56BFF"));
                            return 0;
                        }
                        SETTINGS.prefixColor = color.toUpperCase();
                        saveSettings();
                        refreshTab(ctx.getSource().getServer());
                        ctx.getSource().sendFeedback(() -> Text.literal("[SoulCore] Стандартный цвет обновлён."), false);
                        return 1;
                    })))
                    .then(literal("set").then(argument("player", StringArgumentType.word()).executes(ctx -> {
                        if (!isOperator(ctx.getSource())) return 0;
                        SETTINGS.prefixPlayer = StringArgumentType.getString(ctx, "player");
                        saveSettings();
                        refreshTab(ctx.getSource().getServer());
                        ctx.getSource().sendFeedback(() -> Text.literal("[SoulCore] Префикс включён для " + SETTINGS.prefixPlayer), false);
                        return 1;
                    })))
                    .then(literal("remove").executes(ctx -> {
                        if (!isOperator(ctx.getSource())) return 0;
                        SETTINGS.prefixPlayer = "";
                        SETTINGS.prefixes.clear();
                        saveSettings();
                        refreshTab(ctx.getSource().getServer());
                        ctx.getSource().sendFeedback(() -> Text.literal("[SoulCore] Все префиксы удалены."), false);
                        return 1;
                    })));

            dispatcher.register(literal("soulspawn")
                    .then(literal("underend").executes(ctx -> setSpawnMode(ctx.getSource(), "underend")))
                    .then(literal("normal").executes(ctx -> setSpawnMode(ctx.getSource(), "normal"))));
        });
    }

    private static int setSpawnMode(ServerCommandSource source, String mode) throws com.mojang.brigadier.exceptions.CommandSyntaxException {
        ServerPlayerEntity player = source.getPlayerOrThrow();
        if ("underend".equals(mode)) {
            SETTINGS.spawnModes.put(player.getUuidAsString(), "underend");
            source.sendFeedback(() -> Text.literal("[SoulCore] Возрождение будет происходить в Подэнде."), false);
        } else {
            SETTINGS.spawnModes.remove(player.getUuidAsString());
            source.sendFeedback(() -> Text.literal("[SoulCore] Восстановлено обычное место возрождения."), false);
        }
        saveSettings();
        return 1;
    }

    private static boolean isOperator(ServerCommandSource source) {
        ServerPlayerEntity player = source.getPlayer();
        return player == null || source.getServer().getPlayerManager().isOperator(
                PlayerConfigEntry.fromNickname(player.getName().getString()));
    }

    private static boolean isHost(ServerCommandSource source) {
        try {
            MinecraftServer server = source.getServer();
            if (server == null || !server.isSingleplayer()) return false;
            var host = server.getHostProfile();
            return host != null && source.getName().equalsIgnoreCase(host.name());
        } catch (Exception ignored) { return false; }
    }

    private static String key(String name) { return name.toLowerCase(java.util.Locale.ROOT); }
    private static boolean validColor(String color) { return color != null && color.matches("#[0-9a-fA-F]{6}"); }

    public static PrefixData getPrefixData(String playerName) {
        PrefixData data = SETTINGS.prefixes.get(key(playerName));
        if (data != null) return data;
        if (!SETTINGS.prefixPlayer.isBlank() && playerName.equalsIgnoreCase(SETTINGS.prefixPlayer)) {
            return new PrefixData(SETTINGS.prefixText, SETTINGS.prefixColor);
        }
        return null;
    }

    public static Text makeTabName(ServerPlayerEntity player) {
        PrefixData data = getPrefixData(player.getName().getString());
        if (data == null) return null;
        int rgb = parseColor(data.color);
        Text prefix = Text.literal(data.text).styled(style -> style.withColor(TextColor.fromRgb(rgb)));
        return prefix.copy().append(Text.literal(player.getName().getString()));
    }

    private static int parseColor(String hex) {
        try { if (validColor(hex)) return Integer.parseInt(hex.substring(1), 16); }
        catch (Exception ignored) { }
        return 0xB56BFF;
    }

    public static void refreshTab(MinecraftServer server) {
        if (server == null) return;
        for (ServerPlayerEntity target : server.getPlayerManager().getPlayerList()) {
            server.getPlayerManager().sendToAll(new PlayerListS2CPacket(
                    PlayerListS2CPacket.Action.UPDATE_DISPLAY_NAME, target));
        }
    }

    private static void normalizeSettings() {
        if (SETTINGS.chatAllowlist == null) SETTINGS.chatAllowlist = new HashSet<>();
        if (SETTINGS.prefixes == null) SETTINGS.prefixes = new HashMap<>();
        if (SETTINGS.spawnModes == null) SETTINGS.spawnModes = new HashMap<>();
        if (SETTINGS.prefixText == null) SETTINGS.prefixText = "[CREATOR] ";
        if (!validColor(SETTINGS.prefixColor)) SETTINGS.prefixColor = "#B56BFF";
    }

    private static Settings loadSettings() {
        try {
            if (Files.exists(CONFIG)) {
                try (Reader reader = Files.newBufferedReader(CONFIG)) {
                    Settings loaded = GSON.fromJson(reader, Settings.class);
                    if (loaded != null) return loaded;
                }
            }
        } catch (Exception e) {
            System.err.println("[SoulCore] Could not load config: " + e.getMessage());
        }
        return new Settings();
    }

    public static void saveSettings() {
        try {
            Files.createDirectories(CONFIG.getParent());
            try (Writer writer = Files.newBufferedWriter(CONFIG)) {
                GSON.toJson(SETTINGS, writer);
            }
        } catch (Exception e) {
            System.err.println("[SoulCore] Could not save config: " + e.getMessage());
        }
    }
}
