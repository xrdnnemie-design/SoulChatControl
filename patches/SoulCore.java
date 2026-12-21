// SoulCore 0.4.0
package ru.soulsmp.soulcore;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.mojang.brigadier.arguments.StringArgumentType;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.entity.event.v1.ServerPlayerEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.message.v1.ServerMessageEvents;
import net.fabricmc.fabric.api.resource.v1.ResourceLoader;
import net.fabricmc.fabric.api.resource.v1.pack.PackActivationType;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.block.Blocks;
import net.minecraft.entity.effect.StatusEffectInstance;
import net.minecraft.entity.effect.StatusEffects;
import net.minecraft.network.packet.s2c.play.PlayerListS2CPacket;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.registry.tag.FluidTags;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.PlayerConfigEntry;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.text.TextColor;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.Heightmap;
import net.minecraft.world.World;
import net.minecraft.world.rule.GameRules;
import net.minecraft.world.biome.Biome;

import java.io.Reader;
import java.io.Writer;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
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
    private static final RegistryKey<World> FAR_END_KEY = RegistryKey.of(
            RegistryKeys.WORLD, Identifier.of(MOD_ID, "far_end"));
    public static final Settings SETTINGS = loadSettings();
    private static final Map<String, Set<String>> BIOME_NAMES = Map.of(
            "underend", Set.of("ashen_wastes", "crystal_mire", "dead_stars", "echo_fields",
                    "obsidian_ridges", "soul_mist", "black_ice", "shattered_crown",
                    "void_gardens", "celestial_sky"),
            "wormhole", Set.of("rusted_meadows", "upside_down_forest", "glass_marsh",
                    "hollow_highlands", "ashen_coast", "red_static", "sunken_fields",
                    "fractured_grove", "silent_dunes", "inverted_sky"),
            "iznanka", Set.of("mirror_pines", "pale_bloom", "night_bog", "hanging_vales",
                    "bonewood", "blue_embers", "muted_orchard", "withered_sea",
                    "far_echoes", "floating_crown")
    );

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
        FabricLoader.getInstance().getModContainer(MOD_ID).ifPresent(container -> {
            boolean registered = ResourceLoader.registerBuiltinPack(
                    Identifier.of(MOD_ID, "soulcore"), container, PackActivationType.ALWAYS_ENABLED);
            if (!registered) {
                throw new IllegalStateException("Failed to register SoulCore world-generation datapack.");
            }
        });

        normalizeSettings();

        ServerMessageEvents.ALLOW_CHAT_MESSAGE.register((message, sender, params) -> {
            if (!SETTINGS.chatMuted || SETTINGS.chatAllowlist.stream().anyMatch(
                    name -> name.equalsIgnoreCase(sender.getName().getString()))) return true;
            sender.sendMessage(Text.literal("Чат сейчас замучен."));
            return false;
        });

        // Run before entity ticks so the player is transferred before vanilla void damage.
        ServerTickEvents.START_WORLD_TICK.register(SoulCore::handleVoidTransitions);
        ServerTickEvents.START_WORLD_TICK.register(SoulCore::handleStoryPortals);

        ServerPlayerEvents.AFTER_RESPAWN.register((oldPlayer, newPlayer, alive) -> {
            if (!"underend".equals(SETTINGS.spawnModes.get(newPlayer.getUuidAsString()))) return;
            MinecraftServer server = newPlayer.getCommandSource().getServer();
            if (server == null) return;
            ServerWorld underEnd = server.getWorld(UNDEREND_KEY);
            if (underEnd != null) {
                BlockPos start = findSafeCave(underEnd, new BlockPos(0, 32, 0));
                if (start != null) {
                    newPlayer.teleport(underEnd, start.getX() + 0.5, start.getY(), start.getZ() + 0.5,
                            Set.of(), newPlayer.getYaw(), newPlayer.getPitch(), false);
                    applyTeleportDarkness(newPlayer);
                }
            }
        });

        CommandRegistrationCallback.EVENT.register((dispatcher, registryAccess, environment) -> {
            dispatcher.register(literal("chatmute").executes(ctx -> {
                if (!isOperator(ctx.getSource())) return 0;
                SETTINGS.chatMuted = !SETTINGS.chatMuted;
                saveSettings();
                String state = SETTINGS.chatMuted ? "включён" : "выключен";
                ctx.getSource().sendFeedback(() -> Text.literal("[SoulCore] Мут чата " + state + "."), false);
                return 1;
            }).then(literal("allow")
                    .then(literal("add").then(argument("player", StringArgumentType.word()).executes(ctx -> {
                        if (!isOperator(ctx.getSource())) return 0;
                        String name = StringArgumentType.getString(ctx, "player");
                        SETTINGS.chatAllowlist.add(name);
                        saveSettings();
                        ctx.getSource().sendFeedback(() -> Text.literal("[SoulCore] " + name + " может писать при муте."), false);
                        return 1;
                    })))
                    .then(literal("remove").then(argument("player", StringArgumentType.word()).executes(ctx -> {
                        if (!isOperator(ctx.getSource())) return 0;
                        String name = StringArgumentType.getString(ctx, "player");
                        SETTINGS.chatAllowlist.removeIf(value -> value.equalsIgnoreCase(name));
                        saveSettings();
                        ctx.getSource().sendFeedback(() -> Text.literal("[SoulCore] " + name + " удалён из исключений."), false);
                        return 1;
                    })))
                    .then(literal("list").executes(ctx -> {
                        if (!isOperator(ctx.getSource())) return 0;
                        ctx.getSource().sendFeedback(() -> Text.literal("[SoulCore] Исключения: " + String.join(", ", SETTINGS.chatAllowlist)), false);
                        return 1;
                    }))));

            dispatcher.register(literal("chatunmute").executes(ctx -> {
                if (!isOperator(ctx.getSource())) return 0;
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
                                        String resolvedColor = normalizeColor(color);
                                        if (resolvedColor == null) {
                                            ctx.getSource().sendError(Text.literal("Цвет: red, yellow, green, blue, white, purple, orange или #RRGGBB."));
                                            return 0;
                                        }
                                        SETTINGS.prefixes.put(key(nick), new PrefixData(prefix, resolvedColor));
                                        saveSettings();
                                        refreshTab(ctx.getSource().getServer());
                                        ctx.getSource().sendFeedback(() -> Text.literal("[SoulCore] Префикс установлен: " + nick), false);
                                        return 1;
                                    })))))
                    .then(literal("creator").then(argument("nick", StringArgumentType.word()).executes(ctx -> {
                        if (!isOperator(ctx.getSource())) return 0;
                        String nick = StringArgumentType.getString(ctx, "nick");
                        SETTINGS.prefixes.put(key(nick), new PrefixData("[CREATOR]", "#B56BFF"));
                        saveSettings();
                        refreshTab(ctx.getSource().getServer());
                        ctx.getSource().sendFeedback(() -> Text.literal("[SoulCore] Префикс [CREATOR] включён в табе для " + nick), false);
                        return 1;
                    })))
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
                        String resolvedColor = normalizeColor(color);
                        if (resolvedColor == null) {
                            ctx.getSource().sendError(Text.literal("Цвет: red, yellow, green, blue, white, purple, orange или #RRGGBB."));
                            return 0;
                        }
                        SETTINGS.prefixColor = resolvedColor;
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

            dispatcher.register(literal("underend")
                    .then(argument("biome", StringArgumentType.word()).executes(ctx ->
                            teleportToBiome(ctx.getSource(), UNDEREND_KEY, "underend",
                                    StringArgumentType.getString(ctx, "biome")))));
            dispatcher.register(literal("wormhole")
                    .then(argument("biome", StringArgumentType.word()).executes(ctx ->
                            teleportToBiome(ctx.getSource(), WORMHOLE_KEY, "wormhole",
                                    StringArgumentType.getString(ctx, "biome")))));
            dispatcher.register(literal("iznanka")
                    .then(argument("biome", StringArgumentType.word()).executes(ctx ->
                            teleportToBiome(ctx.getSource(), IZNANKA_KEY, "iznanka",
                                    StringArgumentType.getString(ctx, "biome")))));

            dispatcher.register(literal("overworld").executes(ctx -> {
                ServerCommandSource source = ctx.getSource();
                if (!isOperator(source)) {
                    source.sendError(Text.literal("Недостаточно прав."));
                    return 0;
                }
                ServerPlayerEntity player = source.getPlayerOrThrow();
                ServerWorld overworld = source.getServer().getWorld(World.OVERWORLD);
                if (overworld == null) {
                    source.sendError(Text.literal("Обычный мир недоступен."));
                    return 0;
                }
                BlockPos origin = BlockPos.ofFloored(player.getX(), player.getY(), player.getZ());
                BlockPos safePos = findSafeSurface(overworld, origin);
                if (safePos == null) {
                    safePos = findSafeSurface(overworld, new BlockPos(0,
                            overworld.getTopY(Heightmap.Type.MOTION_BLOCKING_NO_LEAVES, 0, 0), 0));
                }
                if (safePos == null) {
                    source.sendError(Text.literal("Не удалось найти безопасное место в обычном мире."));
                    return 0;
                }
                player.teleport(overworld, safePos.getX() + 0.5, safePos.getY(), safePos.getZ() + 0.5,
                        Set.of(), player.getYaw(), player.getPitch(), false);
                applyTeleportDarkness(player);
                source.sendFeedback(() -> Text.literal("[SoulCore] Возвращение в обычный мир."), false);
                return 1;
            }));

            dispatcher.register(literal("soulbuild").executes(ctx -> {
                if (!isOperator(ctx.getSource())) return 0;
                buildStoryLocations(ctx.getSource().getServer());
                ctx.getSource().sendFeedback(() -> Text.literal(
                        "[SoulCore] Замок, остров Нового Энда, музей и зал воскрешения построены."), false);
                return 1;
            }));

            dispatcher.register(literal("soulspawn")
                    .then(literal("underend").executes(ctx -> setSpawnMode(ctx.getSource(), "underend")))
                    .then(literal("normal").executes(ctx -> setSpawnMode(ctx.getSource(), "normal"))));
        });
    }

    // Fixed cinematic locations: one castle in Wormhole, one island in Far End,
    // and a museum with the resurrection chamber directly underneath it in the Nether.
    private static void buildStoryLocations(MinecraftServer server) {
        ServerWorld wormhole = server.getWorld(WORMHOLE_KEY);
        ServerWorld farEnd = server.getWorld(FAR_END_KEY);
        ServerWorld nether = server.getWorld(World.NETHER);
        if (wormhole == null || farEnd == null || nether == null) {
            throw new IllegalStateException("Story dimensions are not loaded.");
        }
        buildCastle(wormhole);
        buildFarEndIsland(farEnd);
        buildMuseumAndChamber(nether);
    }

    private static void fill(ServerWorld world, int x1, int y1, int z1,
                             int x2, int y2, int z2, net.minecraft.block.Block block) {
        var state = block.getDefaultState();
        for (int x = Math.min(x1, x2); x <= Math.max(x1, x2); x++)
            for (int y = Math.min(y1, y2); y <= Math.max(y1, y2); y++)
                for (int z = Math.min(z1, z2); z <= Math.max(z1, z2); z++)
                    world.setBlockState(new BlockPos(x, y, z), state, 3);
    }

    private static void buildTower(ServerWorld world, int x, int z, int baseY, int height) {
        fill(world, x - 4, baseY, z - 4, x + 4, baseY + height, z + 4, Blocks.DEEPSLATE_BRICKS);
        fill(world, x - 3, baseY + 1, z - 3, x + 3, baseY + height - 1, z + 3, Blocks.AIR);
        fill(world, x - 2, baseY + height, z - 2, x + 2, baseY + height, z + 2, Blocks.POLISHED_BLACKSTONE_BRICKS);
        fill(world, x - 1, baseY + height + 1, z - 1, x + 1, baseY + height + 1, z + 1, Blocks.CRYING_OBSIDIAN);
    }

    private static void buildCastle(ServerWorld world) {
        int y = 96;
        fill(world, -42, y - 2, -42, 42, y - 1, 42, Blocks.POLISHED_BLACKSTONE);
        fill(world, -36, y, -36, 36, y, 36, Blocks.DEEPSLATE_BRICKS);
        fill(world, -36, y + 1, -36, 36, y + 9, -34, Blocks.DEEPSLATE_BRICK_WALL);
        fill(world, -36, y + 1, 34, 36, y + 9, 36, Blocks.DEEPSLATE_BRICK_WALL);
        fill(world, -36, y + 1, -34, -34, y + 9, 34, Blocks.DEEPSLATE_BRICK_WALL);
        fill(world, 34, y + 1, -34, 36, y + 9, 34, Blocks.DEEPSLATE_BRICK_WALL);
        buildTower(world, -30, -30, y, 25);
        buildTower(world, 30, -30, y, 25);
        buildTower(world, -30, 30, y, 25);
        buildTower(world, 30, 30, y, 25);
        fill(world, -14, y, -14, 14, y + 34, 14, Blocks.DEEPSLATE_BRICKS);
        fill(world, -11, y + 1, -11, 11, y + 32, 11, Blocks.AIR);
        fill(world, -16, y + 34, -16, 16, y + 35, 16, Blocks.POLISHED_BLACKSTONE_BRICKS);
        fill(world, -5, y + 1, -15, 5, y + 10, -15, Blocks.BLACKSTONE);
        fill(world, -3, y + 1, -16, 3, y + 8, -16, Blocks.AIR);
        // The portal is a custom amethyst/crying-obsidian gateway; SoulCore handles crossing.
        fill(world, -3, y + 3, 0, 3, y + 9, 0, Blocks.AIR);
        fill(world, -4, y + 2, 0, -4, y + 10, 0, Blocks.CRYING_OBSIDIAN);
        fill(world, 4, y + 2, 0, 4, y + 10, 0, Blocks.CRYING_OBSIDIAN);
        fill(world, -3, y + 2, 0, 3, y + 2, 0, Blocks.AMETHYST_BLOCK);
        fill(world, -3, y + 10, 0, 3, y + 10, 0, Blocks.AMETHYST_BLOCK);
        fill(world, -2, y + 3, -1, 2, y + 9, -1, Blocks.PURPLE_STAINED_GLASS);
    }

    private static void buildFarEndIsland(ServerWorld world) {
        // A single sculpted island; no second island is placed by the build routine.
        for (int y = 0; y <= 13; y++) {
            double radius = 30.0 * Math.sqrt(Math.max(0.0, 1.0 - (y / 15.0)));
            int r = (int) radius;
            fill(world, -r, 88 + y, -r, r, 88 + y, r,
                    y < 5 ? Blocks.END_STONE : (y < 10 ? Blocks.END_STONE_BRICKS : Blocks.PURPUR_BLOCK));
        }
        fill(world, -12, 102, -12, 12, 103, 12, Blocks.END_STONE_BRICKS);
        fill(world, -8, 104, -8, 8, 104, 8, Blocks.PURPUR_BLOCK);
        fill(world, -3, 105, -3, 3, 111, 3, Blocks.PURPUR_PILLAR);
        fill(world, -5, 112, -5, 5, 112, 5, Blocks.END_ROD);
        // Return gate to the Nether museum.
        fill(world, -3, 104, 0, 3, 110, 0, Blocks.AIR);
        fill(world, -4, 103, 0, -4, 111, 0, Blocks.CRYING_OBSIDIAN);
        fill(world, 4, 103, 0, 4, 111, 0, Blocks.CRYING_OBSIDIAN);
        fill(world, -3, 103, 0, 3, 103, 0, Blocks.AMETHYST_BLOCK);
        fill(world, -3, 111, 0, 3, 111, 0, Blocks.AMETHYST_BLOCK);
    }

    private static void buildMuseumAndChamber(ServerWorld world) {
        int y = 72;
        // Museum shell and gallery floor.
        fill(world, -32, y - 2, -38, 32, y - 1, 30, Blocks.POLISHED_BLACKSTONE_BRICKS);
        fill(world, -32, y, -38, 32, y + 18, -36, Blocks.BLACKSTONE);
        fill(world, -32, y, 28, 32, y + 18, 30, Blocks.BLACKSTONE);
        fill(world, -32, y, -36, -30, y + 18, 28, Blocks.BLACKSTONE);
        fill(world, 30, y, -36, 32, y + 18, 28, Blocks.BLACKSTONE);
        fill(world, -30, y, -34, 30, y, 26, Blocks.POLISHED_BLACKSTONE);
        // Long, narrow corridor leads to the floor opening.
        fill(world, -5, y + 1, -35, 5, y + 7, 24, Blocks.AIR);
        fill(world, -5, y + 1, -35, -4, y + 5, 23, Blocks.POLISHED_BLACKSTONE_BRICKS);
        fill(world, 4, y + 1, -35, 5, y + 5, 23, Blocks.POLISHED_BLACKSTONE_BRICKS);
        fill(world, -5, y + 6, -35, 5, y + 6, 23, Blocks.DEEPSLATE_BRICKS);
        fill(world, -2, y, 22, 2, y, 26, Blocks.AIR);
        // Display plinths flank the gallery; they are visual props for filming.
        for (int z = -25; z <= 12; z += 9) {
            fill(world, -18, y + 1, z, -14, y + 2, z + 3, Blocks.QUARTZ_BLOCK);
            fill(world, 14, y + 1, z, 18, y + 2, z + 3, Blocks.QUARTZ_BLOCK);
            fill(world, -17, y + 3, z + 1, -16, y + 5, z + 2, Blocks.AMETHYST_BLOCK);
            fill(world, 16, y + 3, z + 1, 17, y + 5, z + 2, Blocks.AMETHYST_BLOCK);
        }
        // A black cubic chamber is directly below the museum, with an altar at its center.
        fill(world, -28, 2, -28, 28, 25, 28, Blocks.BLACK_CONCRETE);
        fill(world, -26, 3, -26, 26, 24, 26, Blocks.AIR);
        fill(world, -26, 2, -26, 26, 2, 26, Blocks.BLACK_CONCRETE);
        fill(world, -3, 3, -3, 3, 3, 3, Blocks.POLISHED_BLACKSTONE_BRICKS);
        fill(world, -2, 4, -2, 2, 4, 2, Blocks.CRYING_OBSIDIAN);
        fill(world, -1, 5, -1, 1, 5, 1, Blocks.LODESTONE);
        fill(world, 0, 6, 0, 0, 6, 0, Blocks.SOUL_LANTERN);
        // Nether portal frame: players can light it normally to return to the Overworld.
        fill(world, -2, 3, 18, 2, 7, 18, Blocks.OBSIDIAN);
        fill(world, -1, 4, 18, 1, 6, 18, Blocks.AIR);
    }

    private static void handleStoryPortals(ServerWorld world) {
        RegistryKey<World> key = world.getRegistryKey();
        for (ServerPlayerEntity player : List.copyOf(world.getPlayers())) {
            if (key.equals(WORMHOLE_KEY)
                    && player.squaredDistanceTo(0.5, 102.0, 0.5) < 20.0) {
                ServerWorld target = world.getServer().getWorld(FAR_END_KEY);
                if (target != null) {
                    player.teleport(target, 0.5, 106.0, 4.5, Set.of(), player.getYaw(), player.getPitch(), false);
                    applyTeleportDarkness(player);
                }
            } else if (key.equals(FAR_END_KEY)
                    && player.squaredDistanceTo(0.5, 108.0, 0.5) < 20.0) {
                ServerWorld target = world.getServer().getWorld(World.NETHER);
                if (target != null) {
                    player.teleport(target, 0.5, 74.0, -28.5, Set.of(), 0.0f, player.getPitch(), false);
                    applyTeleportDarkness(player);
                }
            } else if (key.equals(World.NETHER)
                    && Math.abs(player.getX()) < 3.0 && Math.abs(player.getZ() - 24.0) < 3.0
                    && player.getY() < 42.0 && player.getY() > 25.0) {
                // The museum floor opening drops into the chamber below; the brief fade hides the transfer.
                player.teleport(world, 0.5, 5.0, 0.5, Set.of(), player.getYaw(), player.getPitch(), false);
                applyTeleportDarkness(player);
            }
        }
    }

    private static void applyTeleportDarkness(ServerPlayerEntity player) {
        // Ambient, particle-free, and hidden from the inventory effect list.
        player.addStatusEffect(new StatusEffectInstance(StatusEffects.DARKNESS, 100, 0, true, false, false));
    }

    private static void handleVoidTransitions(ServerWorld world) {
        RegistryKey<World> current = world.getRegistryKey();
        RegistryKey<World> destination;
        if (current.equals(World.END)) {
            destination = UNDEREND_KEY;
        } else if (current.equals(UNDEREND_KEY)) {
            destination = WORMHOLE_KEY;
        } else {
            return;
        }

        ServerWorld target = world.getServer().getWorld(destination);
        if (target == null) return;

        // Vanilla starts void damage below bottomY - 64. Trigger four blocks
        // earlier, at the start of the world tick, so no void damage is applied.
        double transitionY = world.getBottomY() - 60.0;
        for (ServerPlayerEntity player : List.copyOf(world.getPlayers())) {
            if (player.getY() > transitionY) continue;

            double x = player.getX();
            double z = player.getZ();
            // Start inside the destination build limits, above its actual terrain.
            // Searching nearby avoids spawning inside tall peaks or at the dimension ceiling.
            BlockPos origin = BlockPos.ofFloored(x, 0, z);
            BlockPos start = findFallStart(target, origin);
            if (start == null) {
                start = destination.equals(UNDEREND_KEY)
                        ? findSafeCave(target, new BlockPos(origin.getX(), 32, origin.getZ()))
                        : findSafeSurface(target, origin);
            }
            if (start == null) continue;
            x = start.getX() + 0.5;
            z = start.getZ() + 0.5;
            double y = start.getY();

            var velocity = player.getVelocity();
            double fallDistance = player.fallDistance;
            player.teleport(target, x, y, z, Set.of(),
                    player.getYaw(), player.getPitch(), false);
            player.setVelocity(velocity);
            player.fallDistance = fallDistance;
            player.setOnGround(false);
            applyTeleportDarkness(player);
        }
    }

    private static int teleportToBiome(ServerCommandSource source, RegistryKey<World> dimensionKey,
                                             String dimensionName, String biomeName)
            throws com.mojang.brigadier.exceptions.CommandSyntaxException {
        if (!isOperator(source)) {
            source.sendError(Text.literal("Недостаточно прав."));
            return 0;
        }
        String normalized = biomeName.toLowerCase(java.util.Locale.ROOT);
        if (!BIOME_NAMES.getOrDefault(dimensionName, Set.of()).contains(normalized)) {
            source.sendError(Text.literal("Неизвестный биом. Проверь написание названия."));
            return 0;
        }

        ServerPlayerEntity player = source.getPlayerOrThrow();
        ServerWorld target = source.getServer().getWorld(dimensionKey);
        if (target == null) {
            source.sendError(Text.literal("Измерение не загружено: " + dimensionName));
            return 0;
        }

        RegistryKey<Biome> biomeKey = RegistryKey.of(
                RegistryKeys.BIOME, Identifier.of(MOD_ID, dimensionName + "_" + normalized));
        BlockPos origin = BlockPos.ofFloored(player.getX(), player.getY(), player.getZ());
        var located = target.locateBiome(entry -> entry.matchesKey(biomeKey), origin, 4096, 64, 32);
        if (located == null) {
            source.sendError(Text.literal("Биом не найден в радиусе поиска. Попробуй позже или с другой позиции."));
            return 0;
        }

        BlockPos biomePos = located.getFirst();
        BlockPos safePos = dimensionName.equals("underend")
                ? findSafeCave(target, biomePos, biomeKey) : findSafeSurface(target, biomePos, biomeKey);
        if (safePos == null) {
            source.sendError(Text.literal("Биом найден, но рядом не удалось найти безопасное место."));
            return 0;
        }

        player.teleport(target, safePos.getX() + 0.5, safePos.getY(), safePos.getZ() + 0.5,
                Set.of(), player.getYaw(), player.getPitch(), false);
        applyTeleportDarkness(player);
        source.sendFeedback(() -> Text.literal("[SoulCore] Перемещение в " + dimensionName
                + " / " + normalized + " (" + safePos.getX() + ", " + safePos.getY()
                + ", " + safePos.getZ() + ")."), false);
        return 1;
    }

    private static BlockPos findSafeCave(ServerWorld world, BlockPos center) {
        return findSafeCave(world, center, null);
    }

    private static BlockPos findSafeCave(ServerWorld world, BlockPos center, RegistryKey<Biome> requiredBiome) {
        int[] verticalOffsets = {0, 8, -8, 16, -16, 24, -24, 32, -32, 40, -40, 48, -48, 56, -56, 64, -64};
        for (int radius = 0; radius <= 64; radius += 8) {
            for (int dx = -radius; dx <= radius; dx += 8) {
                for (int dz = -radius; dz <= radius; dz += 8) {
                    if (radius != 0 && Math.abs(dx) != radius && Math.abs(dz) != radius) continue;
                    int x = center.getX() + dx;
                    int z = center.getZ() + dz;
                    for (int dy : verticalOffsets) {
                        int y = center.getY() + dy;
                        if (y <= world.getBottomY() || y >= (world.getBottomY() + world.getHeight()) - 1) continue;
                        BlockPos feet = new BlockPos(x, y, z);
                        BlockPos head = feet.up();
                        BlockPos floor = feet.down();
                        if (requiredBiome != null && !world.getBiome(feet).matchesKey(requiredBiome)) continue;
                        if (!world.getBlockState(feet).isAir()
                                || !world.getBlockState(head).isAir()
                                || !world.getBlockState(feet).getFluidState().isEmpty()) continue;
                        var floorState = world.getBlockState(floor);
                        if (!isSafeFloor(world, floor, floorState)) continue;
                        return feet;
                    }
                }
            }
        }
        return null;
    }

    private static boolean isSafeFloor(ServerWorld world, BlockPos pos, net.minecraft.block.BlockState state) {
        return (state.isSolidBlock(world, pos) || state.getFluidState().isIn(FluidTags.WATER))
                && !state.getFluidState().isIn(FluidTags.LAVA)
                && !state.isOf(Blocks.MAGMA_BLOCK)
                && !state.isOf(Blocks.CAMPFIRE)
                && !state.isOf(Blocks.SOUL_CAMPFIRE)
                && !state.isOf(Blocks.FIRE)
                && !state.isOf(Blocks.SOUL_FIRE)
                && !state.isOf(Blocks.CACTUS)
                && !state.isOf(Blocks.POWDER_SNOW)
                && !state.isOf(Blocks.SWEET_BERRY_BUSH)
                && !state.isOf(Blocks.WITHER_ROSE);
    }

    private static double findUnderEndFallHeight(ServerWorld world, int x, int z) {
        int minY = world.getBottomY() + 2;
        int maxY = world.getBottomY() + world.getHeight() - 3;
        int surfaceY = world.getTopY(Heightmap.Type.MOTION_BLOCKING_NO_LEAVES, x, z);
        // Start a short distance above the local terrain so the player has
        // room to keep falling, while remaining at the same X/Z coordinates.
        return Math.max(minY, Math.min(maxY, surfaceY + 12));
    }

    private static BlockPos findFallStart(ServerWorld world, BlockPos center) {
        // Keep the player below the build ceiling but above tall amplified peaks.
        for (int radius = 0; radius <= 96; radius += 16) {
            for (int dx = -radius; dx <= radius; dx += 16) {
                for (int dz = -radius; dz <= radius; dz += 16) {
                    if (radius != 0 && Math.abs(dx) != radius && Math.abs(dz) != radius) continue;
                    int x = center.getX() + dx;
                    int z = center.getZ() + dz;
                    int surfaceY = world.getTopY(Heightmap.Type.MOTION_BLOCKING_NO_LEAVES, x, z);
                    int y = Math.min(316, (world.getBottomY() + world.getHeight()) - 4);
                    if (surfaceY > y - 2) continue;
                    BlockPos feet = new BlockPos(x, y, z);
                    if (world.getBlockState(feet).isAir() && world.getBlockState(feet.up()).isAir()
                            && world.getBlockState(feet).getFluidState().isEmpty()) return feet;
                }
            }
        }
        return null;
    }

    private static BlockPos findSafeSurface(ServerWorld world, BlockPos center) {
        return findSafeSurface(world, center, null);
    }

    private static BlockPos findSafeSurface(ServerWorld world, BlockPos center, RegistryKey<Biome> requiredBiome) {
        for (int radius = 0; radius <= 32; radius += 8) {
            for (int dx = -radius; dx <= radius; dx += 8) {
                for (int dz = -radius; dz <= radius; dz += 8) {
                    if (radius != 0 && Math.abs(dx) != radius && Math.abs(dz) != radius) continue;
                    int x = center.getX() + dx;
                    int z = center.getZ() + dz;
                    int y = world.getTopY(Heightmap.Type.MOTION_BLOCKING_NO_LEAVES, x, z);
                    if (y <= world.getBottomY() || y >= (world.getBottomY() + world.getHeight()) - 1) continue;
                    BlockPos feet = new BlockPos(x, y, z);
                    BlockPos head = feet.up();
                    BlockPos floor = feet.down();
                    if (requiredBiome != null && !world.getBiome(feet).matchesKey(requiredBiome)) continue;
                    if (!world.getBlockState(feet).isAir()
                            || !world.getBlockState(head).isAir()) continue;
                    var floorState = world.getBlockState(floor);
                    if (!world.getBlockState(feet).getFluidState().isEmpty()
                            || !world.getBlockState(head).getFluidState().isEmpty()) continue;
                    if (!isSafeFloor(world, floor, floorState)) continue;
                    return feet;
                }
            }
        }
        return null;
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

    private static String key(String name) { return name.toLowerCase(java.util.Locale.ROOT); }

    private static String normalizeColor(String value) {
        if (value == null) return null;
        String color = value.toLowerCase(java.util.Locale.ROOT);
        Map<String, String> named = Map.ofEntries(
                Map.entry("red", "#FF5555"), Map.entry("yellow", "#FFFF55"),
                Map.entry("green", "#55FF55"), Map.entry("dark_green", "#00AA00"),
                Map.entry("blue", "#5555FF"), Map.entry("dark_blue", "#0000AA"),
                Map.entry("aqua", "#55FFFF"), Map.entry("cyan", "#55FFFF"),
                Map.entry("dark_aqua", "#00AAAA"), Map.entry("purple", "#AA00AA"),
                Map.entry("light_purple", "#FF55FF"), Map.entry("pink", "#FF69B4"),
                Map.entry("orange", "#FFAA00"), Map.entry("gold", "#FFAA00"),
                Map.entry("white", "#FFFFFF"), Map.entry("gray", "#AAAAAA"),
                Map.entry("grey", "#AAAAAA"), Map.entry("dark_gray", "#555555"),
                Map.entry("black", "#000000"));
        if (named.containsKey(color)) return named.get(color);
        if (color.matches("#[0-9a-f]{6}")) return color.toUpperCase(java.util.Locale.ROOT);
        return null;
    }

    private static boolean validColor(String color) { return normalizeColor(color) != null; }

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
        String prefixText = data.text == null ? "" : data.text;
        if (!prefixText.isEmpty() && !Character.isWhitespace(prefixText.charAt(prefixText.length() - 1))) {
            prefixText += " ";
        }
        Text prefix = Text.literal(prefixText).styled(style -> style.withColor(TextColor.fromRgb(rgb)));
        return Text.empty().append(prefix).append(Text.literal(player.getName().getString()));
    }

    private static int parseColor(String value) {
        try {
            String normalized = normalizeColor(value);
            if (normalized != null) return Integer.parseInt(normalized.substring(1), 16);
        } catch (Exception ignored) { }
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
        String normalizedColor = normalizeColor(SETTINGS.prefixColor);
        SETTINGS.prefixColor = normalizedColor == null ? "#B56BFF" : normalizedColor;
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
